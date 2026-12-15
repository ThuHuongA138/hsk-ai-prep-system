/**
 * Trạm thi HSK trên máy tính (`ExamSessionPage.jsx` — chuẩn giao diện & quy chế `HSK机考 / ChineseTest Client`, AT18–AT22, AT41, AT43):
 * - Bố cục Trạm thi Toàn màn hình (`100dvh`):
 *     + Thanh đỉnh chuẩn máy thi: Thẻ thí sinh (Họ tên, SBD, trạng thái lưu) · Tiến trình phần thi một chiều · Chỉnh cỡ chữ `A / A+ / A++` · Đồng hồ đếm ngược · 1 nút Nộp phần / Nộp bài duy nhất.
 *     + Cột TRÁI cố định: Bảng số câu (`题号导航`) chia theo `一、听力 · 二、阅读 · 三、书写`, khóa chặt các phần đã qua / chưa mở (`严禁跨区`).
 *     + Khung CHÍNH bên phải: Thanh băng Nghe tự động phát không tua ở mép trên · Vùng câu hỏi chính diện (nhóm câu đọc hiểu/ghép từ tự động chia 2 cột Trái ngữ liệu – Phải câu hỏi; câu mẫu `例如` thu gọn mở 1 chạm để không ép nhỏ câu thi thật) · Thanh điều hướng `← Câu trước · ⚑ Đánh dấu · Câu tiếp theo →` ghim cố định cạnh dưới.
 * - Bảo mật cấp độ: giữ kín tên cấp HSK trong suốt quá trình thi (A2).
 * - Phím tắt chuẩn máy thi: `←` / `→` chuyển câu trong phần đang mở (`AT43`), `1–6` / `A–F` chọn phương án, `M` gắn cờ `⚑` (`AT22` tắt khi gõ chữ).
 */
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useNavigationType, useParams } from "react-router-dom";

import Icon from "../../../shared/components/Icon.jsx";
import { mediaUrl } from "../../../shared/utils/format.js";
import { useAuth } from "../../auth/context/AuthContext.jsx";
import { advanceExamSection, getAttempt, resumeExam, saveAnswer, submitAttempt } from "../api/mockTestApi.js";
import { GroupBlock, SingleRow } from "../components/ExamPaper.jsx";
import ExamShell from "../components/ExamShell.jsx";
import ProctoredAudioPlayer from "../components/ProctoredAudioPlayer.jsx";
import QuestionNav from "../components/QuestionNav.jsx";
import "../styles/examFlags.css";
import { buildPaper, formatClock } from "../utils/paper.js";

const flagKey = (id) => `xianglingo-exam-flags-${id}`;
const FONT_KEY = "xianglingo-exam-font";

function readFlags(id) {
  try {
    return new Set(JSON.parse(localStorage.getItem(flagKey(id)) || "[]"));
  } catch {
    return new Set();
  }
}

function readFontScale() {
  try {
    const v = localStorage.getItem(FONT_KEY);
    return ["md", "lg", "xl"].includes(v) ? v : "md";
  } catch {
    return "md";
  }
}

function clearSessionAudioKeys(id) {
  try {
    const prefix = `xianglingo-audio-${id}-`;
    for (let i = sessionStorage.length - 1; i >= 0; i -= 1) {
      const k = sessionStorage.key(i);
      if (k && k.startsWith(prefix)) sessionStorage.removeItem(k);
    }
  } catch {
    /* bỏ qua */
  }
}

function loadPendingAnswers(key) {
  try {
    return JSON.parse(localStorage.getItem(key) || "{}");
  } catch {
    return {};
  }
}

function storePendingAnswers(key, answers) {
  try {
    if (Object.keys(answers).length) localStorage.setItem(key, JSON.stringify(answers));
    else localStorage.removeItem(key);
    return true;
  } catch {
    return false;
  }
}

function isConnectionFailure(error) {
  return error?.status === 0 || error?.status === 408 || error?.status === 429 || error?.status >= 500;
}

export default function ExamSessionPage() {
  const { luotId } = useParams();
  const { token, user } = useAuth();
  const navigate = useNavigate();
  const navType = useNavigationType();
  const [data, setData] = useState(null);
  const [items, setItems] = useState([]);
  const [activeSkill, setActiveSkill] = useState(null);
  const [lockedSkills, setLockedSkills] = useState([]);
  const [remaining, setRemaining] = useState(null);
  const [saving, setSaving] = useState(0);
  const [error, setError] = useState("");
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [sectionConfirmOpen, setSectionConfirmOpen] = useState(false);
  const [advancingSection, setAdvancingSection] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [flags, setFlags] = useState(() => readFlags(luotId));
  const [current, setCurrent] = useState(null);
  const [showExample, setShowExample] = useState(false);
  const [mobilePaletteOpen, setMobilePaletteOpen] = useState(false);
  const [lowWarnDismissed, setLowWarnDismissed] = useState(false);
  const [listeningTapeEnded, setListeningTapeEnded] = useState(false);
  const [fontScale, setFontScale] = useState(readFontScale);
  const [backBlockedOpen, setBackBlockedOpen] = useState(false);

  const deadline = useRef(null);
  const submittedRef = useRef(false);
  const restoredInitRef = useRef(false);
  const canvasRef = useRef(null);
  const mountedRef = useRef(true);
  const [awaitingUpload, setAwaitingUpload] = useState(false);
  const [sendingUpload, setSendingUpload] = useState(false);
  const [reconnectVersion, setReconnectVersion] = useState(0);
  const [pausedSeconds, setPausedSeconds] = useState(null);
  const [resumedClock, setResumedClock] = useState(false);
  const pausedClock = useRef(null);
  const pausedClockKey = useRef(null);
  const clockRevision = useRef(null);
  const pendingKey = `xianglingo-exam-pending-${user?.ma_nguoi_dung ?? user?.id}-${luotId}`;
  const clockKey = pendingKey + "-clock";
  const pendingAnswers = useRef({});
  const uploadLocked = useRef(false);
  const uploadInFlight = useRef(false);
  const totalDeadline = useRef(null);
  const expiryFlushed = useRef(false);
  const saveQueueRef = useRef(Promise.resolve());
  const saveSeqByQRef = useRef({});
  const timedSections = data?.con_lai_phan_giay != null;
  const sectionEnded = remaining === 0;
  const sectionDuration = data?.thoi_luong_phan_giay;
  const listeningPosition = useCallback(
    () => Math.max(0, sectionDuration - Math.max(0, (deadline.current - Date.now()) / 1000)),
    [sectionDuration]
  );

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const goResult = useCallback(() => {
    submittedRef.current = true;
    storePendingAnswers(pendingKey, {});
    storePendingAnswers(clockKey, {});
    if (mountedRef.current) {
      navigate(`/thi-thu/ket-qua/${luotId}`, { replace: true });
    }
  }, [navigate, luotId, pendingKey, clockKey]);

  function handleFontChange(nextScale) {
    setFontScale(nextScale);
    try {
      localStorage.setItem(FONT_KEY, nextScale);
    } catch {
      /* bỏ qua */
    }
  }

  const uploadExpired = useCallback(async () => {
    if (uploadInFlight.current || submittedRef.current) return;
    uploadLocked.current = true;
    setAwaitingUpload(true);
    setRemaining(0);
    setConfirmOpen(false);
    setSectionConfirmOpen(false);

    if (!navigator.onLine) {
      setError("Đã hết giờ. Hệ thống sẽ gửi bài đã lưu khi có mạng lại.");
      return;
    }
    uploadInFlight.current = true;
    setSendingUpload(true);
    setError("");
    try {
      await saveQueueRef.current;
      const answers = Object.values(pendingAnswers.current).map(({ body }) => body);
      const result = await submitAttempt(token, luotId, true, answers);
      if (!mountedRef.current) return;
      if (result.trang_thai === "da_nop") {
        clearSessionAudioKeys(luotId);
        goResult();
      } else {
        setError("Chưa xác nhận được bài đã nộp. Hãy kiểm tra kết nối rồi thử gửi lại.");
      }
    } catch (err) {
      if (mountedRef.current) {
        setError(isConnectionFailure(err)
          ? "Chưa xác nhận được bài đã nộp. Hãy kết nối lại rồi gửi bài đã lưu."
          : err?.message || "Không gửi được bài đã lưu.");
      }
    } finally {
      uploadInFlight.current = false;
      if (mountedRef.current) setSendingUpload(false);
    }
  }, [token, luotId, goResult]);

  const submit = useCallback(
    async (isTimeout = false) => {
      if (submittedRef.current || uploadLocked.current) return;
      window.dispatchEvent(new Event("xianglingo:flush-exam-draft"));
      if (isTimeout) {
        await uploadExpired();
        return;
      }
      submittedRef.current = true;
      setSubmitting(true);
      setError("");
      try {
        await saveQueueRef.current;
        if (Object.keys(pendingAnswers.current).length) {
          throw new Error("Còn câu trả lời chưa đồng bộ. Hãy kiểm tra kết nối trước khi nộp bài.");
        }
        await submitAttempt(token, luotId);
        try {
          localStorage.removeItem(flagKey(luotId));
        } catch {
          /* bỏ qua */
        }
        clearSessionAudioKeys(luotId);
        goResult();
      } catch (err) {
        if (!mountedRef.current) return;
        if (err?.status === 409) {
          goResult();
          return;
        }
        submittedRef.current = false;
        setSubmitting(false);
        setConfirmOpen(false);
        setError(err?.message || "Nộp bài thất bại, hãy kiểm tra mạng rồi bấm Nộp bài lại");
      }
    },
    [token, luotId, goResult, uploadExpired]
  );

  const pauseForDisconnect = useCallback(() => {
    if (uploadLocked.current || submittedRef.current || pausedClock.current || !clockRevision.current || !totalDeadline.current) return;
    const seconds = Math.max(0, Math.ceil((totalDeadline.current - Date.now()) / 1000));
    if (!seconds) return;
    const snapshot = { moc_bat_dau: clockRevision.current, con_lai_giay: seconds };
    pausedClock.current = snapshot;
    pausedClockKey.current = clockKey;
    storePendingAnswers(clockKey, snapshot);
    setPausedSeconds(seconds);
    window.dispatchEvent(new Event("xianglingo:flush-exam-draft"));
  }, [clockKey]);

  const applyAttempt = useCallback((attempt) => {
    const seconds = attempt.con_lai_phan_giay ?? attempt.con_lai_giay;
    deadline.current = Date.now() + seconds * 1000;
    totalDeadline.current = Date.now() + attempt.con_lai_giay * 1000;
    clockRevision.current = attempt.moc_bat_dau;
    expiryFlushed.current = false;
    setData(attempt);
    setItems(attempt.cau_hoi.map((item) => {
      const pending = pendingAnswers.current[item.cau_hoi.id];
      return pending ? { ...item, tra_loi: { ...item.tra_loi, ...pending.body } } : item;
    }));
    setActiveSkill(attempt.ky_nang_hien_tai || null);
    setLockedSkills(attempt.cac_phan_da_khoa || []);
    setCurrent(attempt.vi_tri_hien_tai);
    setRemaining(seconds);
    setLowWarnDismissed(false);
    setConfirmOpen(false);
    setSectionConfirmOpen(false);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    // Reset sạch state khi đổi luotId
    submittedRef.current = false;
    restoredInitRef.current = false;
    saveQueueRef.current = Promise.resolve();
    saveSeqByQRef.current = {};
    pendingAnswers.current = loadPendingAnswers(pendingKey);
    const savedClock = (pausedClockKey.current === clockKey && pausedClock.current) || loadPendingAnswers(clockKey);
    pausedClock.current = savedClock.moc_bat_dau ? savedClock : null;
    pausedClockKey.current = clockKey;
    setPausedSeconds(pausedClock.current?.con_lai_giay ?? null);
    uploadLocked.current = false;
    totalDeadline.current = null;
    setAwaitingUpload(false);
    setSendingUpload(false);
    setFlags(readFlags(luotId));
    setListeningTapeEnded(false);
    setLowWarnDismissed(false);
    setBackBlockedOpen(false);
    setConfirmOpen(false);
    setSectionConfirmOpen(false);
    setCurrent(null);
    setRemaining(null);
    setError("");
    setData(null);
    setItems([]);

    if (pausedClock.current && !navigator.onLine) return () => controller.abort();
    const resumeSnapshot = pausedClock.current;
    const loading = resumeSnapshot
      ? resumeExam(token, luotId, resumeSnapshot, controller.signal)
      : getAttempt(token, luotId, controller.signal);
    loading.then((d) => {
        if (controller.signal.aborted) return;
        pausedClock.current = null;
        storePendingAnswers(clockKey, {});
        setPausedSeconds(null);
        if (d.trang_thai === "cho_gui_lai") {
          uploadExpired();
          return;
        }
        if (d.trang_thai !== "dang_lam") {
          if (navType === "POP") {
            submittedRef.current = true;
            navigate("/hoc-vien/thi-thu", { replace: true });
          } else {
            goResult();
          }
          return;
        }
        applyAttempt(d);
        if (resumeSnapshot) setResumedClock(true);
      })
      .catch((err) => !controller.signal.aborted && err?.name !== "AbortError" && setError(err?.message || "Không tải được bài thi"));
    return () => controller.abort();
  }, [token, luotId, goResult, navType, navigate, applyAttempt, pendingKey, clockKey, reconnectVersion, uploadExpired]);

  useEffect(() => {
    if (!data) return undefined;
    const controller = new AbortController();
    let syncing = false;
    const timer = setInterval(async () => {
      if (!navigator.onLine) pauseForDisconnect();
      if (pausedClock.current || uploadLocked.current) return;
      const left = Math.max(0, Math.ceil((deadline.current - Date.now()) / 1000));
      setRemaining(left);
      if (uploadLocked.current) return;
      if (left <= 1 && !expiryFlushed.current) {
        expiryFlushed.current = true;
        window.dispatchEvent(new Event("xianglingo:flush-exam-draft"));
      }
      if (syncing || submittedRef.current) return;
      if (Date.now() >= totalDeadline.current) {
        clearInterval(timer);
        submit(true);
        return;
      }
      if (left > 0 || !timedSections || !navigator.onLine) return;
      syncing = true;
      try {
        await saveQueueRef.current;
        if (controller.signal.aborted || submittedRef.current) return;
        const updated = await getAttempt(token, luotId, controller.signal);
        if (controller.signal.aborted || submittedRef.current) return;
        if (updated.trang_thai === "cho_gui_lai") {
          clearInterval(timer);
          uploadExpired();
          return;
        }
        if (updated.trang_thai !== "dang_lam") {
          clearSessionAudioKeys(luotId);
          goResult();
          return;
        }
        applyAttempt(updated);
        setError("");
      } catch (err) {
        if (!controller.signal.aborted) setError(err?.message || "Đang kết nối lại để cập nhật phần thi…");
      } finally {
        syncing = false;
      }
    }, 500);
    return () => {
      clearInterval(timer);
      controller.abort();
    };
  }, [data, timedSections, token, luotId, submit, applyAttempt, goResult, uploadExpired, pauseForDisconnect]);

  const toggleFlag = useCallback(
    (no) => {
      if (!no) return;
      setFlags((prev) => {
        const next = new Set(prev);
        if (next.has(no)) next.delete(no);
        else next.add(no);
        try {
          localStorage.setItem(flagKey(luotId), JSON.stringify([...next]));
        } catch {
          /* bỏ qua */
        }
        return next;
      });
    },
    [luotId]
  );

  // Chặn bấm nhầm nút Back (←) trình duyệt làm văng khỏi phòng thi / ngắt băng Nghe (chỉ đẩy tối đa 1 mốc bảo vệ)
  useEffect(() => {
    if (!data) return undefined;
    if (!window.history.state?.hskExamGuard) {
      window.history.pushState({ hskExamGuard: true }, "", window.location.href);
    }
    const onPopState = () => {
      if (submittedRef.current) return;
      window.history.pushState({ hskExamGuard: true }, "", window.location.href);
      setBackBlockedOpen(true);
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, [data]);

  const persist = useCallback(
    (item, patch, { rollbackOnError = true } = {}) => {
      if (uploadLocked.current || submittedRef.current) return;
      const qId = item.cau_hoi.id;
      const body = { cau_hoi_id: qId, ...patch, vi_tri: item.so_cau };
      const previous = item.tra_loi;
      const seq = (saveSeqByQRef.current[qId] || 0) + 1;
      saveSeqByQRef.current[qId] = seq;
      pendingAnswers.current[qId] = { body, skill: item.ky_nang };
      const savedOnDevice = storePendingAnswers(pendingKey, pendingAnswers.current);
      setItems((list) =>
        list.map((i) => (i.cau_hoi.id === qId ? { ...i, tra_loi: { ...i.tra_loi, ...patch } } : i))
      );
      setSaving((n) => n + 1);
      setError("");

      const task = saveQueueRef.current.then(async () => {
        try {
          if (saveSeqByQRef.current[qId] !== seq) return;
          if (!navigator.onLine) {
            setError(savedOnDevice ? "Đáp án đã lưu trên thiết bị, chờ kết nối." : "Không lưu được vào thiết bị. Hãy giữ trang này mở.");
            return;
          }
          const res = await saveAnswer(token, luotId, body);
          if (saveSeqByQRef.current[qId] === seq) {
            delete pendingAnswers.current[qId];
            storePendingAnswers(pendingKey, pendingAnswers.current);
          }
          if (mountedRef.current && res.con_lai_phan_giay == null) {
            deadline.current = Date.now() + res.con_lai_giay * 1000;
            totalDeadline.current = deadline.current;
          }
        } catch (err) {
          if (!mountedRef.current) return;
          if (isConnectionFailure(err)) {
            setError(savedOnDevice
              ? "Đáp án chưa đồng bộ được lưu trên thiết bị này."
              : "Không lưu được vào bộ nhớ thiết bị. Hãy giữ trang này mở để gửi lại.");
            return;
          }
          if (err?.status === 422 && (uploadLocked.current || Date.now() >= deadline.current)) return;
          if (saveSeqByQRef.current[qId] === seq) {
            delete pendingAnswers.current[qId];
            storePendingAnswers(pendingKey, pendingAnswers.current);
          }
          if (rollbackOnError && saveSeqByQRef.current[qId] === seq) {
            setItems((list) => list.map((i) => (i.cau_hoi.id === qId ? { ...i, tra_loi: previous } : i)));
          }
          if (err?.status === 409) {
            goResult();
            return;
          }
          setError(err?.message || "Chưa lưu được câu trả lời, hệ thống vẫn giữ nội dung của bạn — hãy thử lại");
        } finally {
          if (mountedRef.current) setSaving((n) => Math.max(0, n - 1));
        }
      });
      saveQueueRef.current = task;
      return task;
    },
    [token, luotId, goResult, pendingKey]
  );

  useEffect(() => {
    const reconnect = () => {
      if (pausedClock.current) {
        setReconnectVersion((n) => n + 1);
      } else if (uploadLocked.current) {
        uploadExpired();
      } else if (!data) {
        setReconnectVersion((n) => n + 1);
      } else if (Date.now() < deadline.current) {
        for (const item of items) {
          const pending = pendingAnswers.current[item.cau_hoi.id];
          if (pending?.skill === activeSkill) {
            const { phuong_an_chon_id, van_ban } = pending.body;
            persist(item, { phuong_an_chon_id, van_ban });
          }
        }
      }
    };
    window.addEventListener("online", reconnect);
    window.addEventListener("offline", pauseForDisconnect);
    return () => {
      window.removeEventListener("online", reconnect);
      window.removeEventListener("offline", pauseForDisconnect);
    };
  }, [data, items, activeSkill, persist, uploadExpired, pauseForDisconnect]);

  useEffect(() => {
    if (!resumedClock || !data) return;
    setResumedClock(false);
    for (const item of items) {
      const pending = pendingAnswers.current[item.cau_hoi.id];
      if (pending?.skill === activeSkill) {
        const { phuong_an_chon_id, van_ban } = pending.body;
        persist(item, { phuong_an_chon_id, van_ban });
      }
    }
  }, [resumedClock, data, items, activeSkill, persist]);

  const onPick = useCallback(
    (item, optionId) => {
      // Chuẩn nút Radio phần mềm HSK机考: bấm lại phương án đang chọn vẫn giữ nguyên (không tự xóa thành câu trống)
      if (item.tra_loi?.phuong_an_chon_id === optionId) return;
      persist(item, { phuong_an_chon_id: optionId, van_ban: null });
    },
    [persist]
  );

  const onText = useCallback(
    (item, value) => {
      // Không xóa trắng chữ thí sinh đang viết nếu PUT lỗi mạng
      persist(item, { phuong_an_chon_id: null, van_ban: value || null }, { rollbackOnError: false });
    },
    [persist]
  );

  const handleRowPick = useCallback(
    (item, oid) => {
      setCurrent(item.so_cau);
      onPick(item, oid);
    },
    [onPick]
  );

  const handleRowText = useCallback(
    (item, val) => {
      setCurrent(item.so_cau);
      onText(item, val);
    },
    [onText]
  );

  const sections = useMemo(() => buildPaper(items), [items]);
  const scored = useMemo(() => items.filter((i) => !i.la_cau_vi_du), [items]);

  // Gom từng Phần thi thành danh sách Khối câu HSK iBT; câu ví dụ `例如` gắn theo Phần để bật/tắt 1 chạm mà không ép nhỏ câu thật
  const ibtBlocks = useMemo(() => {
    const list = [];
    for (const sec of sections) {
      for (const part of sec.parts) {
        const partExamples = part.blocks.filter((blk) => blk.items.every((x) => x.la_cau_vi_du));
        for (const blk of part.blocks) {
          const scoredInBlk = blk.items.filter((x) => !x.la_cau_vi_du);
          if (scoredInBlk.length === 0) continue;
          list.push({
            ky_nang: sec.ky_nang,
            phanKey: `${sec.ky_nang}-${part.phan}`,
            sectionTitle: sec.title,
            sectionLabel: sec.label,
            partTitle: part.title,
            partFrom: part.from,
            partTo: part.to,
            block: blk,
            examples: partExamples,
            questionNumbers: scoredInBlk.map((x) => x.so_cau),
          });
        }
      }
    }
    return list;
  }, [sections]);

  // Chỉ mở các khối câu thuộc đúng phần kỹ năng hiện tại (`严禁跨区`)
  const sectionBlocks = useMemo(
    () => (activeSkill ? ibtBlocks.filter((b) => b.ky_nang === activeSkill) : ibtBlocks),
    [ibtBlocks, activeSkill]
  );

  const activeSecScored = useMemo(
    () => (activeSkill ? scored.filter((i) => i.ky_nang === activeSkill) : scored),
    [scored, activeSkill]
  );

  const curSecIdx = useMemo(
    () => (activeSkill ? sections.findIndex((s) => s.ky_nang === activeSkill) : 0),
    [sections, activeSkill]
  );
  const activeSectionMeta = curSecIdx >= 0 ? sections[curSecIdx] : sections[0] || null;
  const nextSectionMeta = curSecIdx >= 0 && curSecIdx < sections.length - 1 ? sections[curSecIdx + 1] : null;

  // Khôi phục đúng câu đang làm trong phần đang mở khi mở đề / F5 (AT18)
  useEffect(() => {
    if (!data || restoredInitRef.current || activeSecScored.length === 0) return;
    restoredInitRef.current = true;
    const savedPos = data.vi_tri_hien_tai;
    const validTarget = activeSecScored.some((i) => i.so_cau === savedPos) ? savedPos : activeSecScored[0].so_cau;
    setCurrent(validTarget);
  }, [data, activeSecScored]);

  const activeBlockIdx = useMemo(() => {
    if (!sectionBlocks.length) return 0;
    if (current != null) {
      const idx = sectionBlocks.findIndex((b) => b.questionNumbers.includes(current));
      if (idx >= 0) return idx;
    }
    return 0;
  }, [sectionBlocks, current]);

  const activeBlock = sectionBlocks[activeBlockIdx] || null;

  // Đóng ngăn Ví dụ mẫu khi sang phần mới để câu thi thật luôn chiếm trọn khung nhìn
  useEffect(() => {
    setShowExample(false);
  }, [activeBlock?.phanKey]);

  const goToQuestion = useCallback(
    (no) => {
      const target = scored.find((i) => i.so_cau === no);
      if (target && activeSkill && target.ky_nang !== activeSkill) return;
      const staysInSameGroup = activeBlock?.questionNumbers?.length > 1 && activeBlock.questionNumbers.includes(no);
      setCurrent(no);
      setMobilePaletteOpen(false);
      if (staysInSameGroup) {
        requestAnimationFrame(() => {
          document.getElementById(`q-${no}`)?.scrollIntoView({ behavior: "smooth", block: "nearest" });
        });
      } else if (canvasRef.current) {
        canvasRef.current.scrollTop = 0;
      }
    },
    [scored, activeSkill, activeBlock]
  );

  function stepBlock(delta) {
    const nextIdx = activeBlockIdx + delta;
    if (nextIdx >= 0 && nextIdx < sectionBlocks.length) {
      goToQuestion(sectionBlocks[nextIdx].questionNumbers[0]);
    }
  }

  const handleAdvanceSection = useCallback(async () => {
    if (advancingSection || submitting || saving > 0) return;
    setAdvancingSection(true);
    setError("");
    try {
      const res = await advanceExamSection(token, luotId);
      setActiveSkill(res.ky_nang_hien_tai);
      setLockedSkills(res.cac_phan_da_khoa || []);
      deadline.current = Date.now() + res.con_lai_giay * 1000;
      setSectionConfirmOpen(false);
      setConfirmOpen(false);
      setCurrent(res.vi_tri_hien_tai);
      if (canvasRef.current) canvasRef.current.scrollTop = 0;
    } catch (err) {
      if (err?.status === 409) {
        goResult();
        return;
      }
      setError(err?.message || "Chưa thể chuyển sang phần thi tiếp theo");
      setSectionConfirmOpen(false);
    } finally {
      setAdvancingSection(false);
    }
  }, [advancingSection, submitting, saving, token, luotId, goResult]);

  const unanswered = useMemo(
    () => scored.filter((i) => !i.tra_loi?.phuong_an_chon_id && !(i.tra_loi?.van_ban || "").trim()).map((i) => i.so_cau),
    [scored]
  );
  const unansweredInActiveSec = useMemo(
    () =>
      activeSecScored
        .filter((i) => !i.tra_loi?.phuong_an_chon_id && !(i.tra_loi?.van_ban || "").trim())
        .map((i) => i.so_cau),
    [activeSecScored]
  );
  const answered = scored.length - unanswered.length;
  const activeSecAnswered = activeSecScored.length - unansweredInActiveSec.length;
  const flaggedInActiveSec = useMemo(
    () => activeSecScored.map((i) => i.so_cau).filter((no) => flags.has(no)),
    [activeSecScored, flags]
  );

  // AT22, AT43: Phím tắt mũi tên Trái/Phải khóa biên trong phần đang mở; 1–6 / A–F chọn đáp án; M gắn cờ ⚑
  useEffect(() => {
    if (
      !data ||
      confirmOpen ||
      sectionConfirmOpen ||
      backBlockedOpen ||
      submitting ||
      advancingSection ||
      sectionEnded ||
      !activeSecScored.length
    ) {
      return undefined;
    }
    const onKeyDown = (e) => {
      if (e.ctrlKey || e.altKey || e.metaKey) return;
      const tag = (e.target?.tagName || "").toLowerCase();
      if (["input", "textarea", "select"].includes(tag) || e.target?.isContentEditable) return; // AT22

      const activeItem = activeSecScored.find((i) => i.so_cau === current) || activeSecScored[0];
      if (!activeItem) return;

      if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
        // AT43: Chỉ điều hướng trong phạm vi phần kỹ năng đang mở
        const idx = activeSecScored.findIndex((i) => i.so_cau === activeItem.so_cau);
        const nextIdx = e.key === "ArrowRight" ? idx + 1 : idx - 1;
        if (nextIdx >= 0 && nextIdx < activeSecScored.length) {
          e.preventDefault();
          goToQuestion(activeSecScored[nextIdx].so_cau);
        }
        return;
      }

      const keyUpper = e.key.toUpperCase();
      if (keyUpper === "M") {
        e.preventDefault();
        toggleFlag(activeItem.so_cau);
        return;
      }

      let optIdx = -1;
      if (/^[1-6]$/.test(keyUpper)) optIdx = Number(keyUpper) - 1;
      else if (/^[A-F]$/.test(keyUpper)) optIdx = keyUpper.charCodeAt(0) - 65;

      if (optIdx >= 0 && ["chon_mot", "dung_sai", "chon_bo_chung"].includes(activeItem.cau_hoi.dang)) {
        const opts =
          activeItem.cau_hoi.dang === "chon_bo_chung"
            ? data.ngu_lieu?.[activeItem.cau_cha_id]?.phuong_an ?? []
            : activeItem.cau_hoi.phuong_an ?? [];
        if (optIdx < opts.length) {
          e.preventDefault();
          onPick(activeItem, opts[optIdx].id);
        }
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [
    data,
    confirmOpen,
    sectionConfirmOpen,
    backBlockedOpen,
    submitting,
    advancingSection,
    sectionEnded,
    activeSecScored,
    current,
    goToQuestion,
    onPick,
    toggleFlag,
  ]);

  if (pausedSeconds !== null) {
    return (
      <ExamShell title="Đã tạm dừng vì mất kết nối">
        <p>Còn {Math.floor(pausedSeconds / 60)} phút {pausedSeconds % 60} giây. Khi có mạng, hệ thống sẽ khôi phục đồng hồ và cho bạn làm tiếp.</p>
        {error && <p role="alert" className="lv-alert">{error}</p>}
        <button type="button" className="xbtn" onClick={() => setReconnectVersion((n) => n + 1)}>
          Kết nối lại
        </button>
      </ExamShell>
    );
  }

  if (awaitingUpload) {
    return (
      <ExamShell title="Đã hết giờ làm bài">
        <p>Đáp án chưa đồng bộ được giữ trên thiết bị này. Hệ thống sẽ gửi bài khi thiết bị kết nối lại.</p>
        {error && <p role="alert" className="lv-alert">{error}</p>}
        <button type="button" className="xbtn" onClick={uploadExpired} disabled={sendingUpload}>
          {sendingUpload ? "Đang gửi bài…" : "Gửi bài đã lưu"}
        </button>
      </ExamShell>
    );
  }

  if (error && !data) {
    return (
      <ExamShell title="Phòng thi thử">
        <p role="alert" className="lv-alert">
          {error}
        </p>
      </ExamShell>
    );
  }
  if (!data) {
    return (
      <ExamShell title="Phòng thi thử">
        <p className="lv-muted">Đang khởi tạo trạm thi HSK bảo mật…</p>
      </ExamShell>
    );
  }

  const low = remaining !== null && remaining <= 300;
  const sharedAudioUrl = mediaUrl(data.de.tep_audio_chung);
  const maxAudioPlays = data.so_luot_nghe_toi_da || 1;
  const activeNo = current ?? activeBlock?.questionNumbers?.[0];

  const candidateInfo = {
    name: user?.ho_ten || "Thí sinh dự thi",
    code: `SBD ${String(user?.id || 0).padStart(4, "0")}-${luotId}`,
    saveText: saving > 0 ? "Đang lưu…" : Object.keys(pendingAnswers.current).length ? "Chưa đồng bộ" : "✓ Đã lưu",
  };

  // Thanh tiến trình 3 phần một chiều đặt ngay trung tâm Header chuẩn HSK机考
  const headerCenter = (
    <div className="ibt-ws-steps" aria-label="Tiến trình các phần thi">
      {sections.map((sec, idx) => {
        const secScored = scored.filter((i) => i.ky_nang === sec.ky_nang);
        const secDone = secScored.filter(
          (i) => i.tra_loi?.phuong_an_chon_id || (i.tra_loi?.van_ban || "").trim()
        ).length;
        const isActive = activeSkill === sec.ky_nang;
        const isPastLocked = lockedSkills.includes(sec.ky_nang);
        return (
          <span key={sec.ky_nang} className="ibt-ws-step-wrap">
            {idx > 0 && <span className="ibt-ws-step-sep" aria-hidden="true">▸</span>}
            <span
              className={`ibt-ws-step${isActive ? " is-active" : ""}${isPastLocked ? " is-done" : ""}`}
              title={
                isPastLocked
                  ? "Phần thi đã khóa sau khi nộp phần"
                  : isActive
                    ? "Phần thi đang mở"
                    : "Phần thi chưa mở"
              }
            >
              <b>{sec.title}</b>
              <small>
                {isPastLocked
                  ? `🔒 ${secDone}/${secScored.length}`
                  : isActive
                    ? `${secDone}/${secScored.length}`
                    : "Chưa mở"}
              </small>
            </span>
          </span>
        );
      })}
    </div>
  );

  return (
    <ExamShell
      workstation
      title={data.on_tong_hop ? "Ôn tổng hợp" : "Kỳ thi năng lực Hán ngữ"}
      candidate={candidateInfo}
      center={headerCenter}
      fontScale={fontScale}
      onFontScaleChange={handleFontChange}
      right={
        <>
          <span
            className={`ibt-ws-timer${low ? " is-low" : ""}`}
            role="timer"
            aria-live={low ? "polite" : "off"}
            aria-label={timedSections ? `Thời gian còn lại phần ${activeSectionMeta?.label}` : "Thời gian còn lại"}
          >
            <small>{timedSections ? `Còn lại · ${activeSectionMeta?.label}` : "Còn lại"}</small>
            <strong>{formatClock(remaining ?? 0)}</strong>
          </span>

          {nextSectionMeta ? !timedSections && (
            <button
              type="button"
              className="ibt-ws-submitbtn"
              onClick={() => setSectionConfirmOpen(true)}
              disabled={advancingSection || submitting}
            >
              Nộp phần {activeSectionMeta?.label} →
            </button>
          ) : (
            <button
              type="button"
              className="ibt-ws-submitbtn ibt-ws-submitbtn--final"
              onClick={() => setConfirmOpen(true)}
              disabled={submitting || remaining === 0}
            >
              Nộp bài (交卷)
            </button>
          )}
        </>
      }
    >
      <div className="ibt-ws-grid">
        {/* ==================== CỘT TRÁI CỐ ĐỊNH: BẢNG SỐ CÂU (`题号导航`) ==================== */}
        {mobilePaletteOpen && (
          <div className="ibt-ws-scrim" aria-hidden="true" onClick={() => setMobilePaletteOpen(false)} />
        )}
        <aside className={`ibt-ws-palette${mobilePaletteOpen ? " is-open" : ""}`} aria-label="Bảng điều hướng câu hỏi">
          <div className="ibt-ws-palette__head">
            <div>
              <strong>Bảng câu hỏi</strong>
              <span>
                Đã trả lời <b>{answered}</b>/{scored.length}
              </span>
            </div>
            <button
              type="button"
              className="ibt-ws-palette__close"
              onClick={() => setMobilePaletteOpen(false)}
              aria-label="Đóng bảng câu hỏi"
            >
              ✕
            </button>
          </div>

          <div className="ibt-ws-palette__scroll">
            <QuestionNav
              items={items}
              sections={sections}
              mode="do"
              flags={flags}
              current={activeNo}
              onSelect={goToQuestion}
              activeSkill={activeSkill}
              lockedSkills={lockedSkills}
            />
          </div>

          <div className="ibt-ws-palette__foot">
            <div className="ibt-legend" aria-hidden="true">
              <span>
                <i className="lg-ans" /> Đã làm
              </span>
              <span>
                <i /> Chưa làm
              </span>
              <span>
                <i className="lg-cur" /> Đang mở
              </span>
              <span>
                <i className="lg-flg" /> Đánh dấu ⚑
              </span>
            </div>

            {flaggedInActiveSec.length > 0 && (
              <p className="ibt-ws-flag-summary">⚑ Đánh dấu: {flaggedInActiveSec.join(", ")}</p>
            )}

            <p className="ibt-shortcut-hint">
              Phím tắt: <code>←</code> <code>→</code> chuyển câu · <code>1–6</code> / <code>A–F</code> chọn ·{" "}
              <code>M</code> gắn cờ
            </p>
          </div>
        </aside>

        {/* ==================== KHUNG CHÍNH BÊN PHẢI: TRẠM LÀM ĐỀ (`主答题区`) ==================== */}
        <main className="ibt-ws-stage">
          {/* 1. Thanh phát băng Nghe tích hợp sát mép trên (tự động phát 1.0x, chống tua) */}
          {activeSkill === "nghe" && sharedAudioUrl && (
            <div className="ibt-ws-audiobar">
              <ProctoredAudioPlayer
                src={sharedAudioUrl}
                storageKey={`xianglingo-audio-${luotId}-sec-nghe`}
                variant="section"
                maxPlays={1}
                autoPlay
                getTimelinePosition={timedSections ? listeningPosition : undefined}
                onAllPlaysEnded={() => setListeningTapeEnded(true)}
              />
            </div>
          )}

          {/* Thông báo kết thúc băng Nghe chuẩn HSK机考: nhắc rà nhanh và chuyển sang phần Đọc */}
          {!timedSections && activeSkill === "nghe" && listeningTapeEnded && nextSectionMeta && (
            <div className="ibt-ws-lowbanner" role="status">
              <span>
                🔔 <b>Băng Nghe đã phát xong:</b>{" "}
                {unansweredInActiveSec.length > 0
                  ? `Bạn còn ${unansweredInActiveSec.length} câu Nghe chưa chọn đáp án — hãy hoàn tất ngay rồi nộp phần Nghe.`
                  : `Bạn đã trả lời đủ ${activeSecScored.length}/${activeSecScored.length} câu Nghe — hãy bấm "Nộp phần Nghe →" để sang phần ${nextSectionMeta.label}.`}
              </span>
              <button type="button" onClick={() => setSectionConfirmOpen(true)}>
                Nộp phần Nghe →
              </button>
            </div>
          )}

          {/* Cảnh báo 5 phút cuối chuẩn máy thi HSK */}
          {low && !lowWarnDismissed && (
            <div className="ibt-ws-lowbanner" role="status">
              <span>
                <b>Sắp hết giờ{timedSections ? ` phần ${activeSectionMeta?.label}` : " làm bài"}.</b>{" "}
                {timedSections && nextSectionMeta ? `Hệ thống tự chuyển sang phần ${nextSectionMeta.label} lúc ` : "Hệ thống tự nộp bài lúc "}
                <code>00:00</code>.
              </span>
              <button type="button" onClick={() => setLowWarnDismissed(true)}>
                Đã hiểu
              </button>
            </div>
          )}

          {error && (
            <div role="alert" className="ibt-ws-errbanner">
              <span>{error}</span>
              <button type="button" onClick={() => setError("")}>
                Đóng
              </button>
            </div>
          )}

          {/* 2. Thanh tiêu đề Phần thi & Câu đang mở + Nút mở Câu ví dụ mẫu (`例如`) */}
          {activeBlock && (
            <div className="ibt-ws-qhead">
              <div className="ibt-ws-qhead__left">
                <button
                  type="button"
                  className="ibt-ws-mobile-navbtn"
                  onClick={() => setMobilePaletteOpen(true)}
                >
                  ☰ Bảng câu ({answered}/{scored.length})
                </button>
                <span className="ibt-part-pill">
                  {activeBlock.sectionTitle} · {activeBlock.partTitle}
                </span>
                {activeBlock.partFrom && (
                  <span className="ibt-stage-head__range">
                    (第 {activeBlock.partFrom}
                    {activeBlock.partTo !== activeBlock.partFrom ? `–${activeBlock.partTo}` : ""} 题)
                  </span>
                )}
                <span className="ibt-ws-qbadge">
                  {activeBlock.questionNumbers.length > 1
                    ? `Câu ${activeBlock.questionNumbers[0]}–${activeBlock.questionNumbers[activeBlock.questionNumbers.length - 1]}`
                    : `Câu ${activeBlock.questionNumbers[0]}`}
                </span>
              </div>

              <div className="ibt-ws-qhead__right">
                {activeBlock.examples.length > 0 && (
                  <button
                    type="button"
                    className={`ibt-example-toggle${showExample ? " is-open" : ""}`}
                    onClick={() => setShowExample((v) => !v)}
                  >
                    <Icon name="book" size={15} />
                    <span>{showExample ? "Ẩn câu mẫu (例如)" : "Xem câu mẫu (例如)"}</span>
                  </button>
                )}
                <span className="ibt-ws-secstat">
                  Phần {activeBlock.sectionLabel}: <b>{activeSecAnswered}</b>/{activeSecScored.length}
                </span>
              </div>
            </div>
          )}

          {/* 3. Vùng nội dung câu hỏi chính diện (chỉ cuộn bên trong vùng này nếu bài đọc dài) */}
          <div className="ibt-ws-canvas" ref={canvasRef}>
            {activeBlock && showExample && activeBlock.examples.length > 0 && (
              <div className="ibt-example-box">
                <div className="ibt-example-box__head">
                  <span className="ibt-example-box__tag">Câu ví dụ mẫu đầu phần (例如 · Không tính điểm)</span>
                  <button type="button" className="ibt-example-box__close" onClick={() => setShowExample(false)}>
                    Đóng ✕
                  </button>
                </div>
                {activeBlock.examples.map((exBlk, idx) =>
                  exBlk.group ? (
                    <GroupBlock
                      key={`ex-g-${idx}`}
                      mode="do"
                      block={exBlk}
                      passage={data.ngu_lieu[exBlk.group]}
                      onPick={() => {}}
                      disabled
                    />
                  ) : (
                    <SingleRow
                      key={`ex-s-${idx}`}
                      mode="do"
                      item={exBlk.items[0]}
                      onPick={() => {}}
                      onText={() => {}}
                      disabled
                    />
                  )
                )}
              </div>
            )}

            {activeBlock && (
              <div className={`ibt-ws-question-card${activeBlock.block.group ? " is-group" : " is-single"}`}>
                <div className="ibt-ws-qcard-head">
                  <span className="ibt-ws-qcard-no">
                    {activeBlock.questionNumbers.length > 1
                      ? `第 ${activeBlock.questionNumbers[0]}–${activeBlock.questionNumbers[activeBlock.questionNumbers.length - 1]} 题`
                      : `第 ${activeBlock.questionNumbers[0]} 题`}
                  </span>
                  <span className="ibt-ws-qcard-guide">
                    {activeBlock.ky_nang === "nghe"
                      ? "Nghe băng đang phát và chọn đáp án đúng"
                      : activeBlock.ky_nang === "viet"
                        ? "Hoàn thành câu trả lời bằng tiếng Trung"
                        : "Đọc kỹ đề bài và chọn đáp án đúng"}
                  </span>
                </div>
                {activeBlock.block.group ? (
                  <GroupBlock
                    key={`g-${activeBlock.block.group}`}
                    mode="do"
                    block={activeBlock.block}
                    passage={data.ngu_lieu[activeBlock.block.group]}
                    activeQuestionNo={activeNo}
                    onFocusQuestion={setCurrent}
                    onPick={handleRowPick}
                    disabled={submitting || advancingSection || remaining === 0}
                    luotId={luotId}
                    showItemAudio={activeBlock.ky_nang === "nghe" && !sharedAudioUrl}
                    maxAudioPlays={maxAudioPlays}
                  />
                ) : (
                  <SingleRow
                    key={activeBlock.block.items[0].cau_hoi.id}
                    mode="do"
                    item={activeBlock.block.items[0]}
                    onPick={handleRowPick}
                    onText={handleRowText}
                    disabled={submitting || advancingSection || remaining === 0}
                    luotId={luotId}
                    showItemAudio={activeBlock.ky_nang === "nghe" && !sharedAudioUrl}
                    maxAudioPlays={maxAudioPlays}
                  />
                )}
              </div>
            )}
          </div>

          {/* 4. Thanh điều hướng ghim cố định cạnh dưới (`上一题 · 标记 · 下一题`) */}
          {activeBlock && (
            <footer className="ibt-ws-foot">
              <div className="ibt-ws-foot__flags">
                {activeBlock.questionNumbers.map((no) => (
                  <button
                    key={no}
                    type="button"
                    className={`ibt-ws-flagbtn${flags.has(no) ? " is-on" : ""}`}
                    onClick={() => toggleFlag(no)}
                    aria-pressed={flags.has(no)}
                  >
                    <span aria-hidden="true">⚑</span>{" "}
                    {activeBlock.questionNumbers.length > 1
                      ? `${flags.has(no) ? "Đã đánh dấu" : "Đánh dấu"} câu ${no}`
                      : flags.has(no)
                        ? `Đã đánh dấu xem lại (Câu ${no})`
                        : "Đánh dấu xem lại (Phím M)"}
                  </button>
                ))}
              </div>

              <div className="ibt-ws-foot__nav">
                <button
                  type="button"
                  className="xbtn xbtn--ghost xbtn--sm"
                  disabled={activeBlockIdx <= 0}
                  onClick={() => stepBlock(-1)}
                >
                  ← Câu trước (上一题)
                </button>
                {activeBlockIdx < sectionBlocks.length - 1 ? (
                  <button type="button" className="xbtn xbtn--sm" onClick={() => stepBlock(1)}>
                    Câu tiếp theo (下一题) →
                  </button>
                ) : nextSectionMeta ? !timedSections && (
                  <button
                    type="button"
                    className="xbtn xbtn--sm"
                    onClick={() => setSectionConfirmOpen(true)}
                    disabled={advancingSection || submitting}
                  >
                    Nộp phần {activeBlock.sectionLabel} · Sang phần {nextSectionMeta.label} →
                  </button>
                ) : (
                  <button
                    type="button"
                    className="xbtn xbtn--sm"
                    onClick={() => setConfirmOpen(true)}
                    disabled={submitting || remaining === 0}
                  >
                    Kiểm tra & Nộp bài (交卷)
                  </button>
                )}
              </div>
            </footer>
          )}
        </main>
      </div>

      {/* HỘP XÁC NHẬN CHỐT KHÓA MỘT CHIỀU & CHUYỂN PHẦN KỸ NĂNG (`Nghe → Đọc → Viết`) */}
      {sectionConfirmOpen && nextSectionMeta && (
        <div className="xt-dialog" role="dialog" aria-modal="true" aria-labelledby="xt-sec-confirm-title">
          <div className="xt-dialog__box">
            {unansweredInActiveSec.length > 0 ? (
              <>
                <h2 id="xt-sec-confirm-title">Chưa thể nộp phần {activeSectionMeta?.label}</h2>
                <p>
                  Phần <b>{activeSectionMeta?.label}</b> còn <b>{unansweredInActiveSec.length} câu chưa trả lời</b>. Theo
                  quy chế HSK máy tính, sau khi chuyển sang phần <b>{nextSectionMeta.label}</b> bạn sẽ{" "}
                  <b>không thể quay lại</b> phần này — hãy hoàn thành đủ các câu bên dưới trước:
                </p>
                <div className="xt-flagjump">
                  {unansweredInActiveSec.map((no) => (
                    <button
                      key={no}
                      type="button"
                      className="xt-nav__btn"
                      onClick={() => {
                        setSectionConfirmOpen(false);
                        goToQuestion(no);
                      }}
                    >
                      {no}
                    </button>
                  ))}
                </div>
                <div className="lv-actions">
                  <button
                    type="button"
                    className="xbtn"
                    onClick={() => {
                      setSectionConfirmOpen(false);
                      goToQuestion(unansweredInActiveSec[0]);
                    }}
                  >
                    Đi tới câu {unansweredInActiveSec[0]}
                  </button>
                  <button type="button" className="xbtn xbtn--ghost" onClick={() => setSectionConfirmOpen(false)}>
                    Đóng
                  </button>
                </div>
              </>
            ) : (
              <>
                <h2 id="xt-sec-confirm-title">
                  Nộp khóa phần {activeSectionMeta?.label} để sang phần {nextSectionMeta.label}?
                </h2>
                <p>
                  Bạn đã trả lời đủ{" "}
                  <b>
                    {activeSecScored.length}/{activeSecScored.length}
                  </b>{" "}
                  câu của phần <b>{activeSectionMeta?.label}</b>. Lưu ý theo quy chế HSK trên máy tính (严禁跨区): ngay
                  khi mở phần <b>{nextSectionMeta.label}</b>, phần <b>{activeSectionMeta?.label}</b> sẽ bị{" "}
                  <b>khóa vĩnh viễn</b> và không thể quay lại xem hay sửa đáp án.
                </p>
                {flaggedInActiveSec.length > 0 && (
                  <div className="xt-flagjump">
                    <span>Câu đang đánh dấu ⚑ trong phần này:</span>
                    {flaggedInActiveSec.map((no) => (
                      <button
                        key={no}
                        type="button"
                        className="xt-nav__btn is-flag"
                        onClick={() => {
                          setSectionConfirmOpen(false);
                          goToQuestion(no);
                        }}
                      >
                        {no}
                      </button>
                    ))}
                  </div>
                )}
                <div className="lv-actions">
                  <button
                    type="button"
                    className="xbtn"
                    onClick={handleAdvanceSection}
                    disabled={advancingSection || saving > 0}
                  >
                    {advancingSection ? "Đang khóa & mở phần tiếp…" : `Xác nhận sang phần ${nextSectionMeta.label}`}
                  </button>
                  <button
                    type="button"
                    className="xbtn xbtn--ghost"
                    onClick={() => setSectionConfirmOpen(false)}
                    disabled={advancingSection}
                  >
                    Quay lại kiểm tra phần {activeSectionMeta?.label}
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      )}

      {/* HỘP XÁC NHẬN NỘP BÀI THI CUỐI CÙNG (AT19) */}
      {confirmOpen && (
        <div className="xt-dialog" role="dialog" aria-modal="true" aria-labelledby="xt-confirm-title">
          <div className="xt-dialog__box">
            {!timedSections && unansweredInActiveSec.length > 0 ? (
              <>
                <h2 id="xt-confirm-title">Chưa thể nộp bài sớm</h2>
                <p>
                  Bạn còn <b>{unansweredInActiveSec.length} câu tính điểm chưa trả lời</b> trong phần{" "}
                  <b>{activeSectionMeta?.label}</b>. Hãy chọn số câu bên dưới để hoàn thành trước khi nộp bài:
                </p>
                <div className="xt-flagjump">
                  {unansweredInActiveSec.map((no) => (
                    <button
                      key={no}
                      type="button"
                      className="xt-nav__btn"
                      onClick={() => {
                        setConfirmOpen(false);
                        goToQuestion(no);
                      }}
                    >
                      {no}
                    </button>
                  ))}
                </div>
                <div className="lv-actions">
                  {unansweredInActiveSec[0] && (
                    <button
                      type="button"
                      className="xbtn"
                      onClick={() => {
                        setConfirmOpen(false);
                        goToQuestion(unansweredInActiveSec[0]);
                      }}
                    >
                      Đi tới câu {unansweredInActiveSec[0]}
                    </button>
                  )}
                  <button type="button" className="xbtn xbtn--ghost" onClick={() => setConfirmOpen(false)}>
                    Đóng
                  </button>
                </div>
              </>
            ) : (
              <>
                <h2 id="xt-confirm-title">Xác nhận nộp bài thi (交卷)?</h2>
                <p>
                  Bạn đã trả lời{" "}
                  <b>
                    {answered}/{scored.length}
                  </b>{" "}
                  câu tính điểm của kỳ thi.
                </p>
                {flaggedInActiveSec.length > 0 && (
                  <div className="xt-flagjump">
                    <span>Câu bạn đang đánh dấu xem lại ở phần cuối:</span>
                    {flaggedInActiveSec.map((no) => (
                      <button
                        key={no}
                        type="button"
                        className="xt-nav__btn is-flag"
                        onClick={() => {
                          setConfirmOpen(false);
                          goToQuestion(no);
                        }}
                      >
                        {no}
                      </button>
                    ))}
                  </div>
                )}
                <div className="lv-actions">
                  <button
                    type="button"
                    className="xbtn"
                    onClick={() => submit(false)}
                    disabled={submitting || saving > 0}
                  >
                    {submitting ? "Đang chấm & nộp bài…" : "Xác nhận nộp bài"}
                  </button>
                  <button
                    type="button"
                    className="xbtn xbtn--ghost"
                    onClick={() => setConfirmOpen(false)}
                    disabled={submitting}
                  >
                    Quay lại làm bài
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      )}

      {/* HỘP CHẶN NÚT BACK (←) CỦA TRÌNH DUYỆT TRONG GIỜ LÀM BÀI */}
      {backBlockedOpen && (
        <div className="xt-dialog" role="dialog" aria-modal="true" aria-labelledby="xt-back-title">
          <div className="xt-dialog__box">
            <h2 id="xt-back-title">Đang trong giờ làm bài thi bảo mật</h2>
            <p>
              Nút <b>Quay lại (Back)</b> của trình duyệt đã được khóa để bảo vệ phiên thi và không làm gián đoạn băng
              Nghe. Đồng hồ máy chủ vẫn đang đếm ngược — vui lòng hoàn thành bài thi và bấm nộp theo quy chế.
            </p>
            <div className="lv-actions">
              <button type="button" className="xbtn" onClick={() => setBackBlockedOpen(false)}>
                Quay lại làm bài
              </button>
            </div>
          </div>
        </div>
      )}
    </ExamShell>
  );
}
