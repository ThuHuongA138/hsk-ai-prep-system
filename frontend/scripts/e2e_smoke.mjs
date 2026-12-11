/**
 * E2E Smoke & Responsive Audit qua Chrome/Edge DevTools Protocol (không cần cài thêm package).
 *
 * Cách chạy (khi backend :8000 và frontend :5173 đang bật):
 *   node frontend/scripts/e2e_smoke.mjs
 *   node frontend/scripts/e2e_smoke.mjs --base=http://localhost:5173
 */
import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const args = Object.fromEntries(
  process.argv.slice(2).filter((a) => a.startsWith("--")).map((a) => {
    const [k, ...v] = a.slice(2).split("=");
    return [k, v.join("=") || "true"];
  }),
);
const BASE = (args.base || process.env.E2E_BASE_URL || "http://localhost:5173").replace(/\/$/, "");
const VIEWPORTS = [
  { name: "desktop", width: 1440, height: 900, mobile: false },
  { name: "mobile", width: 375, height: 812, mobile: true },
];

function loadTestAccounts() {
  const file = path.resolve("backend/.env.test-accounts");
  const env = { ...process.env };
  if (existsSync(file)) {
    for (const line of readFileSync(file, "utf8").split(/\r?\n/)) {
      const m = line.match(/^\s*([A-Za-z0-9_]+)\s*=\s*(.+?)\s*$/);
      if (m && !line.trim().startsWith("#") && !(m[1] in env)) {
        env[m[1]] = m[2].replace(/^['"]|['"]$/g, "");
      }
    }
  }
  return env;
}

function findBrowser() {
  const candidates = [
    process.env.E2E_BROWSER,
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
    "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
  ].filter(Boolean);
  return candidates.find((p) => existsSync(p)) || null;
}

function launchBrowser(bin, userDataDir) {
  return new Promise((resolve, reject) => {
    const proc = spawn(bin, [
      "--headless=new",
      "--disable-gpu",
      "--no-first-run",
      "--no-default-browser-check",
      "--remote-debugging-port=0",
      `--user-data-dir=${userDataDir}`,
      "about:blank",
    ], { stdio: ["ignore", "pipe", "pipe"] });

    const timer = setTimeout(() => {
      proc.kill();
      reject(new Error("Quá thời gian mở trình duyệt headless"));
    }, 15000);

    let buf = "";
    const onData = (chunk) => {
      buf += chunk.toString();
      const m = buf.match(/DevTools listening on (ws:\/\/[^\s]+)/);
      if (m) {
        clearTimeout(timer);
        resolve({ proc, wsUrl: m[1] });
      }
    };
    proc.stderr.on("data", onData);
    proc.stdout.on("data", onData);
    proc.on("error", (err) => {
      clearTimeout(timer);
      reject(err);
    });
  });
}

class CdpSession {
  constructor(ws) {
    this.ws = ws;
    this.id = 0;
    this.pending = new Map();
    this.listeners = new Map();
    ws.addEventListener("message", (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message));
        else resolve(msg.result);
      } else if (msg.method && this.listeners.has(msg.method)) {
        for (const fn of this.listeners.get(msg.method)) fn(msg.params);
      }
    });
  }
  send(method, params = {}, sessionId = undefined) {
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params, ...(sessionId ? { sessionId } : {}) }));
    });
  }
  on(method, fn) {
    if (!this.listeners.has(method)) this.listeners.set(method, []);
    this.listeners.get(method).push(fn);
  }
  async evalExpr(expression, sessionId) {
    const res = await this.send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }, sessionId);
    if (res.exceptionDetails) {
      throw new Error(res.exceptionDetails.exception?.description || res.exceptionDetails.text || "Eval error");
    }
    return res.result?.value;
  }
}

const wait = (ms) => new Promise((r) => setTimeout(r, ms));

async function checkRoute(cdp, sid, route, vp, errors) {
  const startLen = errors.length;
  await cdp.send("Emulation.setDeviceMetricsOverride", {
    width: vp.width,
    height: vp.height,
    deviceScaleFactor: vp.mobile ? 2 : 1,
    mobile: vp.mobile,
  }, sid);

  await cdp.send("Page.navigate", { url: `${BASE}${route}` }, sid);
  await wait(900);

  const report = await cdp.evalExpr(`(() => {
    const doc = document.documentElement;
    const bodyText = (document.body?.innerText || "").trim();
    const overflowPx = doc.scrollWidth - doc.clientWidth;
    const h1 = document.querySelector("h1")?.textContent?.trim() || "";
    const alerts = [...document.querySelectorAll('[role="alert"]')].map(el => el.textContent.trim()).filter(Boolean);
    return { overflowPx, textLen: bodyText.length, h1, alerts, path: location.pathname };
  })()`, sid);

  if (report.textLen < 15) {
    errors.push(`[${vp.name}] ${route}: trang trống (${report.textLen} ký tự)`);
  }
  if (report.overflowPx > 1) {
    errors.push(`[${vp.name}] ${route} (${report.path}): tràn ngang +${report.overflowPx}px`);
  }
  if (errors.length === startLen) {
    console.log(`PASS [${vp.name}] ${route} -> ${report.path} (h1="${report.h1.slice(0, 40)}")`);
  }
}

async function loginRole(cdp, sid, name, email, password) {
  await cdp.evalExpr(`(() => { localStorage.clear(); sessionStorage.clear(); })()`, sid);
  await cdp.send("Page.navigate", { url: `${BASE}/dang-nhap` }, sid);
  await wait(700);
  const ok = await cdp.evalExpr(`(async () => {
    const emailEl = document.querySelector('input[type="email"]');
    const passEl = document.querySelector('input[type="password"]');
    const btn = document.querySelector('form button[type="submit"]');
    if (!emailEl || !passEl || !btn) return "missing_form";
    const setVal = (el, val) => {
      const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set;
      setter.call(el, val);
      el.dispatchEvent(new Event("input", { bubbles: true }));
    };
    setVal(emailEl, ${JSON.stringify(email)});
    setVal(passEl, ${JSON.stringify(password)});
    btn.click();
    return "submitted";
  })()`, sid);
  if (ok !== "submitted") throw new Error(`Không tìm thấy form đăng nhập (${ok})`);

  for (let i = 0; i < 16; i += 1) {
    await wait(300);
    const pathNow = await cdp.evalExpr(`location.pathname`, sid);
    if (pathNow && !pathNow.startsWith("/dang-nhap")) return true;
  }
  const alertText = await cdp.evalExpr(`document.querySelector('[role="alert"]')?.textContent?.trim() || ""`, sid);
  throw new Error(`Đăng nhập ${name} không chuyển trang (${alertText || "kiểm tra backend :8000 / tài khoản test"})`);
}

async function main() {
  try {
    const ping = await fetch(BASE);
    if (!ping.ok) throw new Error(`HTTP ${ping.status}`);
  } catch (err) {
    console.error(`Không kết nối được frontend tại ${BASE} (${err.message}). Hãy bật frontend (:5173) trước.`);
    process.exit(2);
  }
  try {
    const apiPing = await fetch(`${BASE}/api/tai-lieu`);
    if (apiPing.status >= 502) {
      console.error(`Backend (:8000) chưa chạy (proxy ${BASE}/api trả HTTP ${apiPing.status}). Hãy bật backend trước rồi chạy lại.`);
      process.exit(2);
    }
  } catch (err) {
    console.error(`Không gọi được API qua ${BASE}/api (${err.message}). Hãy bật backend (:8000).`);
    process.exit(2);
  }

  const bin = findBrowser();
  if (!bin) {
    console.error("Không tìm thấy Chrome hoặc Edge trên máy.");
    process.exit(2);
  }

  const env = loadTestAccounts();
  const userDataDir = mkdtempSync(path.join(tmpdir(), "hsk-e2e-"));
  const { proc, wsUrl } = await launchBrowser(bin, userDataDir);
  const ws = new WebSocket(wsUrl);
  await new Promise((res, rej) => {
    ws.addEventListener("open", res);
    ws.addEventListener("error", rej);
  });

  const cdp = new CdpSession(ws);
  const errors = [];

  try {
    const { targetInfos } = await cdp.send("Target.getTargets");
    const pageTarget = targetInfos.find((t) => t.type === "page") || (await cdp.send("Target.createTarget", { url: "about:blank" }));
    const { sessionId: sid } = await cdp.send("Target.attachToTarget", { targetId: pageTarget.targetId, flatten: true });
    await cdp.send("Page.enable", {}, sid);
    await cdp.send("Runtime.enable", {}, sid);
    await cdp.send("Network.enable", {}, sid);

    cdp.on("Runtime.exceptionThrown", (p) => {
      errors.push(`[JS exception] ${p.exceptionDetails?.exception?.description || p.exceptionDetails?.text}`);
    });
    cdp.on("Runtime.consoleAPICalled", (p) => {
      if (p.type === "error") {
        const msg = p.args?.map((a) => a.value ?? a.description).join(" ");
        errors.push(`[Console error] ${msg}`);
      }
    });
    cdp.on("Network.responseReceived", (p) => {
      const status = p.response?.status;
      const url = p.response?.url || "";
      if (url.startsWith(BASE) || url.includes("/api/")) {
        if (status >= 500 || status === 422) {
          errors.push(`[HTTP ${status}] ${url}`);
        }
      }
    });

    for (const vp of VIEWPORTS) {
      for (const r of ["/", "/dang-nhap", "/dang-ky", "/quen-mat-khau"]) {
        await checkRoute(cdp, sid, r, vp, errors);
      }
    }

    const roles = [
      {
        name: "Học viên",
        email: env.HV_EMAIL,
        pass: env.HV_MAT_KHAU,
        routes: [
          "/hoc-vien", "/hoc-vien/tai-lieu", "/hoc-vien/on-luyen", "/hoc-vien/on-luyen/nghe",
          "/hoc-vien/so-tay-cau-sai", "/hoc-vien/thi-thu", "/hoc-vien/lich-su-thi",
          "/hoc-vien/thong-ke", "/hoc-vien/tai-lieu", "/hoc-vien/ca-nhan",
        ],
      },
      {
        name: "Giảng viên",
        email: env.GV_EMAIL,
        pass: env.GV_QTV_MAT_KHAU,
        routes: [
          "/giang-vien", "/giang-vien/cap-do", "/giang-vien/tu-vung", "/giang-vien/cau-hoi",
          "/giang-vien/cau-hoi/ai", "/giang-vien/chat-luong", "/giang-vien/bo-de",
          "/giang-vien/bo-de/moi", "/giang-vien/bo-de/ai", "/giang-vien/bo-de/ai-tung-phan",
          "/giang-vien/bai-luyen", "/giang-vien/hoc-lieu", "/giang-vien/cham-viet", "/giang-vien/bao-loi",
        ],
      },
      {
        name: "Quản trị viên",
        email: env.QTV_EMAIL,
        pass: env.GV_QTV_MAT_KHAU,
        routes: ["/quan-tri", "/quan-tri/tai-khoan", "/quan-tri/vai-tro", "/quan-tri/nhat-ky"],
      },
    ];

    for (const role of roles) {
      if (!role.email || !role.pass) {
        console.warn(`SKIP ${role.name}: thiếu thông tin đăng nhập`);
        continue;
      }
      await loginRole(cdp, sid, role.name, role.email, role.pass);
      for (const vp of VIEWPORTS) {
        for (const r of role.routes) {
          await checkRoute(cdp, sid, r, vp, errors);
        }
      }
    }

    if (errors.length) {
      console.error("\nPHÁT HIỆN LỖI E2E:");
      for (const e of errors) console.error(" -", e);
      process.exitCode = 1;
    } else {
      console.log("\nE2E SMOKE OK: 0 lỗi console, 0 HTTP 5xx/422, 0 tràn ngang Desktop & Mobile.");
    }
  } finally {
    try { await cdp.send("Browser.close"); } catch {}
    ws.close();
    proc.kill();
    await Promise.race([new Promise((r) => proc.once("exit", r)), wait(1500)]);
    try {
      rmSync(userDataDir, { recursive: true, force: true, maxRetries: 4, retryDelay: 150 });
    } catch {
      // Chrome Crashpad trên Windows có thể giữ lock ngắn khi thoát
    }
  }
}

main().catch((err) => {
  console.error("E2E ERROR:", err);
  process.exit(1);
});
