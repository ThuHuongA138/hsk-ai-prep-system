// Chạy: node --test frontend/src/shared/utils/regressions.test.js
import assert from "node:assert/strict";
import test from "node:test";

import { http, SESSION_EXPIRED_EVENT } from "../api/httpClient.js";
import { canCheck, clearDraft, loadDraft, missingMedia, saveDraft, setAt } from "../../features/lecturer/utils/aiExamParts.js";
import { SCORED_TYPES } from "../../features/lecturer/utils/questionForm.js";
import { rankOf } from "./rank.js";

test("httpClient hỗ trợ FormData (không ép Content-Type JSON) và trả lỗi an toàn khi non-JSON", async () => {
  const origFetch = globalThis.fetch;
  const origWindow = globalThis.window;
  const events = [];
  globalThis.window = {
    dispatchEvent: (ev) => events.push(ev),
  };

  try {
    let seenHeaders = null;
    let seenBody = null;
    globalThis.fetch = async (_url, opts) => {
      seenHeaders = opts.headers;
      seenBody = opts.body;
      return new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    };
    const fd = new FormData();
    fd.append("file", new Blob(["abc"], { type: "text/plain" }), "test.txt");
    const res = await http.post("/api/test", fd, { token: "tok" });
    assert.equal(res.ok, true);
    assert.equal(seenHeaders["Content-Type"], undefined);
    assert.equal(seenHeaders.Authorization, "Bearer tok");
    assert.equal(seenBody instanceof FormData, true);

    globalThis.fetch = async () =>
      new Response("<html>502 Bad Gateway</html>", {
        status: 502,
        headers: { "Content-Type": "text/html" },
      });
    await assert.rejects(
      () => http.get("/api/test", { token: "tok" }),
      (err) => err.status === 502 && err.message === "Lỗi máy chủ, vui lòng thử lại",
    );

    globalThis.fetch = async () =>
      new Response(JSON.stringify({ detail: "Tài khoản đã bị khóa" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      });
    await assert.rejects(
      () => http.get("/api/test", { token: "tok" }),
      (err) => err.status === 401 && err.message === "Tài khoản đã bị khóa",
    );
    assert.equal(events.length, 1);
    assert.equal(events[0].type, SESSION_EXPIRED_EVENT);
    assert.equal(events[0].detail.message, "Tài khoản đã bị khóa");
  } finally {
    globalThis.fetch = origFetch;
    globalThis.window = origWindow;
  }
});

test("aiExamParts kiểm tra thiếu media, gán bất biến và tách riêng nháp từng cấp", () => {
  const card = {
    loi: null,
    muc: {
      noi_dung: "听录音",
      tep_audio: null,
      loi_nghe: "你好",
      lua_chon: [{ tep_hinh: "a.png" }, { tep_hinh: "" }],
    },
  };
  assert.equal(missingMedia(card.muc).length, 2);
  assert.equal(canCheck(card), false);

  const updated = setAt(setAt(card.muc, ["tep_audio"], "x.mp3"), ["lua_chon", 1, "tep_hinh"], "b.png");
  assert.equal(missingMedia(updated).length, 0);
  assert.equal(canCheck({ loi: null, muc: updated }), true);
  assert.equal(card.muc.tep_audio, null);

  const origStorage = globalThis.localStorage;
  const store = new Map();
  globalThis.localStorage = {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
  };
  try {
    saveDraft(1, { chu_de: "HSK1" });
    saveDraft(2, { chu_de: "HSK2" });
    assert.equal(loadDraft(1).chu_de, "HSK1");
    assert.equal(loadDraft(2).chu_de, "HSK2");
    clearDraft(1);
    assert.equal(loadDraft(1), null);
    assert.equal(loadDraft(2).chu_de, "HSK2");
  } finally {
    globalThis.localStorage = origStorage;
  }
});

test("questionForm & rank hoạt động đúng biên", () => {
  assert.deepEqual(SCORED_TYPES, ["viet_mo", "dich_cau"]);
  const low = rankOf(0);
  assert.equal(low.bac, 1);
  assert.ok(low.con_thieu > 0);
  const top = rankOf(999999);
  assert.equal(top.next, null);
  assert.equal(top.ti_le, 1);
});
