/**
 * Bài Đánh giá trình độ đầu vào 11 câu + Adaptive Retest 4 câu.
 * - Làm liền mạch Câu 1 → Câu 10 trên một khung tập trung, sạch sẽ:
 *     + Chưa điền / chưa chọn câu trả lời thì khóa nút Tiếp theo.
 *     + Nếu không biết thì bấm "Bỏ qua": hệ thống lưu trạng thái chưa biết và chuyển NGAY sang câu kế tiếp,
 *       TUYỆT ĐỐI KHÔNG tự hiện đáp án hay làm lộ cấp thăm dò.
 * - Khi hoàn thành Câu 10/10: hiện trạng thái tổng hợp kết quả,
 *   xác định cấp HSK mở khóa và các lỗ hổng kiến thức, sau đó tự động vào thẳng Trang chủ (`/hoc-vien`).
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import xiangFace from "../../../assets/images/xiang/home/xiang_face.webp";
import "../../../layouts/staffShell.css";
import HanziText from "../../../shared/components/HanziText.jsx";
import Icon from "../../../shared/components/Icon.jsx";
import { CHOICE, LATIN, Option, SKILL, instruction } from "../../../shared/components/LessonParts.jsx";
import SentenceBuilder, { isPieceList } from "../../../shared/components/SentenceBuilder.jsx";
import "../../../shared/styles/aiDiagnostic.css";
import { useTheme } from "../../../shared/hooks/useTheme.js";
import { mediaUrl } from "../../../shared/utils/format.js";
import { useAuth } from "../../auth/context/AuthContext.jsx";
import "../../../shared/styles/catalog.css";
import "../../mock_test/styles/mockTest.css";
import "../../practice/styles/practice.css";
import {
  analyzePlacement,
  getPlacementGate,
  getPlacementResult,
  getPlacementSession,
  reportBrokenAudio,
  skipPlacement,
  startPlacement,
  submitPlacementStep,
} from "../api/placementApi.js";
import "../styles/placement.css";

const RESULT_STEPS = [
  "Đang chấm điểm và đối chiếu trọng số HSK 1–4…",
  "Đang phân tích điểm yếu theo 4 kỹ năng và quyền Vượt chủ đề…",
  "Đang thiết lập trình độ HSK mở khóa và gợi ý lộ trình ôn luyện…",
];

function parseLuotParam(raw) {
  return raw && /^\d+$/.test(raw) ? Number(raw) : null;
}

function countWords(str) {
  const trimmed = (str || "").trim();
  return trimmed ? trimmed.split(/\s+/).length : 0;
}

export default function PlacementTestPage() {
  const { luotId: paramLuotId } = useParams();
  const parsedParamId = parseLuotParam(paramLuotId);
  const { token, logout } = useAuth();
  const navigate = useNavigate();
  const [theme] = useTheme();

  const [luotId, setLuotId] = useState(parsedParamId);
  const [reloadTick, setReloadTick] = useState(0);
  const [step, setStep] = useState(null);
  const [showWelcome, setShowWelcome] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [analyzingFinal, setAnalyzingFinal] = useState(false);
  const [scanStage, setScanStage] = useState(0);
  const [analyzeErr, setAnalyzeErr] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [brokenAudioId, setBrokenAudioId] = useState(null); // id câu có thẻ audio báo lỗi tải/phát
  const [pick, setPick] = useState(null);
  const [text, setText] = useState("");
  const stepStartedAt = useRef(Date.now());
  const analyzingLuotRef = useRef(null);
  const pollTimerRef = useRef(null);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      if (pollTimerRef.current) clearTimeout(pollTimerRef.current);
    };
  }, []);

  // Đồng bộ luotId khi tham số URL thay đổi
  useEffect(() => {
    if (parsedParamId !== luotId) {
      setLuotId(parsedParamId);
      setStep(null);
      setShowWelcome(false);
      setPick(null);
      setText("");
      setError("");
      setNotice("");
      setBrokenAudioId(null);
    }
  }, [parsedParamId]); // eslint-disable-line react-hooks/exhaustive-deps

  // Hàm chạy bước chấm & phân tích cuối bài -> mở thẳng màn Kết quả để học viên xem lại từng câu rồi bấm Bắt đầu học
  const runFinalAnalysis = useCallback(
    async (targetLuotId, forceRetry = false) => {
      if (!targetLuotId) return;
      if (!forceRetry && analyzingLuotRef.current === targetLuotId) return;
      analyzingLuotRef.current = targetLuotId;
      if (pollTimerRef.current) {
        clearTimeout(pollTimerRef.current);
        pollTimerRef.current = null;
      }

      setAnalyzingFinal(true);
      setAnalyzeErr("");
      setScanStage(0);

      const finish = () => {
        if (!mountedRef.current) return;
        analyzingLuotRef.current = null;
        window.dispatchEvent(new Event("xianglingo:stats"));
        navigate(`/danh-gia-dau-vao/ket-qua/${targetLuotId}`, { replace: true });
      };

      const pollUntilDone = (attempt = 0) => {
        if (!mountedRef.current) return;
        if (attempt >= 30) {
          analyzingLuotRef.current = null;
          setAnalyzeErr("Quá trình phân tích mất nhiều thời gian hơn dự kiến. Bạn bấm Thử phân tích lại nhé.");
          return;
        }
        pollTimerRef.current = setTimeout(async () => {
          try {
            const res = await getPlacementResult(token, targetLuotId);
            if (!mountedRef.current) return;
            if (res?.trang_thai_phan_tich === "xong") {
              finish();
              return;
            }
            if (res?.trang_thai_phan_tich === "loi") {
              analyzingLuotRef.current = null;
              setAnalyzeErr("Quá trình phân tích tạm thời gián đoạn. Bạn bấm Thử phân tích lại nhé.");
              return;
            }
            pollUntilDone(attempt + 1);
          } catch (err) {
            if (!mountedRef.current) return;
            analyzingLuotRef.current = null;
            setAnalyzeErr(err?.message || "Quá trình phân tích tạm thời gián đoạn. Bạn bấm Thử lại nhé.");
          }
        }, 2000);
      };

      try {
        const res = await analyzePlacement(token, targetLuotId);
        if (!mountedRef.current) return;
        if (res?.trang_thai_phan_tich === "xong") {
          finish();
          return;
        }
        if (res?.trang_thai_phan_tich === "dang") {
          pollUntilDone(0);
          return;
        }
        analyzingLuotRef.current = null;
        setAnalyzeErr("Quá trình phân tích tạm thời gián đoạn. Bạn bấm Thử phân tích lại nhé.");
      } catch (err) {
        if (!mountedRef.current) return;
        analyzingLuotRef.current = null;
        setAnalyzeErr(err?.message || "Quá trình phân tích tạm thời gián đoạn. Bạn bấm Thử lại nhé.");
      }
    },
    [token, navigate]
  );

  useEffect(() => {
    if (!analyzingFinal || analyzeErr) return undefined;
    const timer = setInterval(() => {
      setScanStage((prev) => (prev < RESULT_STEPS.length - 1 ? prev + 1 : prev));
    }, 1500);
    return () => clearInterval(timer);
  }, [analyzingFinal, analyzeErr]);

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    setError("");

    async function bootstrap() {
      setLoading(true);
      try {
        if (luotId) {
          const s = await getPlacementSession(token, luotId, controller.signal);
          if (!active) return;
          if (s.trang_thai === "da_nop") {
            const gateCheck = await getPlacementGate(token, controller.signal);
            if (!active) return;
            if (gateCheck.da_danh_gia_xong) {
              navigate(`/danh-gia-dau-vao/ket-qua/${luotId}`, { replace: true });
              return;
            }
            setLoading(false);
            runFinalAnalysis(luotId);
            return;
          }
          setStep(s.hien_tai);
          stepStartedAt.current = Date.now();
          return;
        }

        const gate = await getPlacementGate(token, controller.signal);
        if (!active) return;
        if (gate.da_danh_gia_xong && gate.ket_qua_gan_nhat?.luot_id) {
          navigate(`/danh-gia-dau-vao/ket-qua/${gate.ket_qua_gan_nhat.luot_id}`, { replace: true });
          return;
        }
        if (gate.da_co_tien_do) {
          navigate("/hoc-vien", { replace: true });
          return;
        }
        if (gate.ket_qua_gan_nhat?.luot_id) {
          const doneId = gate.ket_qua_gan_nhat.luot_id;
          navigate(`/danh-gia-dau-vao/ket-qua/${doneId}`, { replace: true });
          return;
        }
        if (gate.luot_dang_lam_id) {
          navigate(`/danh-gia-dau-vao/lam-bai/${gate.luot_dang_lam_id}`, { replace: true });
          return;
        }

        // Chưa bắt đầu phiên đánh giá -> hiện màn hình chào hỏi phân luồng người dùng
        setShowWelcome(true);
      } catch (err) {
        if (active && err?.name !== "AbortError") {
          setError(err?.message || "Không mở được bài đánh giá trình độ");
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    bootstrap();
    return () => {
      active = false;
      controller.abort();
    };
  }, [luotId, token, navigate, runFinalAnalysis, reloadTick]);

  async function sendStep(skip = false) {
    if (!step || !luotId || busy || analyzingFinal) return;
    const q = step.cau_hoi;
    const hasAnswer = CHOICE.includes(q.dang) ? pick != null : Boolean(text.trim());
    if (!skip && !hasAnswer) return;

    const elapsed = Math.max(1, Math.round((Date.now() - stepStartedAt.current) / 1000));
    const body = {
      cau_hoi_id: q.id,
      phuong_an_chon_id: !skip && CHOICE.includes(q.dang) ? pick : null,
      van_ban: !skip && !CHOICE.includes(q.dang) ? text.trim() || null : null,
      bo_qua: skip,
      thoi_gian_lam_giay: elapsed,
    };
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const res = await submitPlacementStep(token, luotId, body);
      setPick(null);
      setText("");
      if (res.da_nop) {
        setBusy(false);
        runFinalAnalysis(luotId);
        return;
      }
      setStep(res.hien_tai);
      stepStartedAt.current = Date.now();
      if (res.bat_retest && res.cap_retest) {
        setNotice(
          `Hệ thống phát hiện phần nền HSK ${res.cap_retest} chưa có câu đúng. Hãy làm thêm 4 câu xác nhận nền HSK ${res.cap_retest} để tránh xếp nhầm cấp.`
        );
      }
    } catch (err) {
      setError(err?.message || "Chưa lưu được thao tác, bạn thử lại nhé");
    } finally {
      setBusy(false);
    }
  }

  async function handleReportAudio() {
    if (!step || !luotId || busy || analyzingFinal) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const res = await reportBrokenAudio(token, luotId, step.cau_hoi.id);
      setPick(null);
      setText("");
      if (res.da_nop) {
        setBusy(false);
        runFinalAnalysis(luotId);
        return;
      }
      setStep(res.hien_tai);
      stepStartedAt.current = Date.now();
      if (res.bat_retest && res.cap_retest) {
        setNotice(
          `Đã ghi nhận lỗi âm thanh. Hệ thống bật thêm 4 câu xác nhận nền HSK ${res.cap_retest} trước khi chốt trình độ.`
        );
      } else {
        setNotice("Đã ghi nhận lỗi âm thanh. Câu đó không tính điểm và không tính là kiến thức yếu.");
      }
    } catch (err) {
      setError(err?.message || "Chưa gửi được báo lỗi âm thanh");
    } finally {
      setBusy(false);
    }
  }

  // Phím tắt 1..4 chọn nhanh phương án trắc nghiệm
  useEffect(() => {
    function onKey(e) {
      if (!step || busy || analyzingFinal || ["INPUT", "TEXTAREA"].includes(e.target.tagName)) return;
      const q = step.cau_hoi;
      const n = Number(e.key);
      if (CHOICE.includes(q.dang) && n >= 1 && n <= step.phuong_an.length) {
        setPick(step.phuong_an[n - 1].id);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [step, busy, analyzingFinal]);

  async function handleStartTest() {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const created = await startPlacement(token);
      setShowWelcome(false);
      setLuotId(created.luot_id);
      navigate(`/danh-gia-dau-vao/lam-bai/${created.luot_id}`, { replace: true });
    } catch (err) {
      setError(err?.message || "Không mở được bài đánh giá trình độ.");
    } finally {
      setBusy(false);
    }
  }

  async function handleSkipSurvey() {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const res = await skipPlacement(token);
      window.dispatchEvent(new Event("xianglingo:stats"));
      navigate(`/danh-gia-dau-vao/ket-qua/${res.luot_id}`, { replace: true });
    } catch (err) {
      setError(err?.message || "Chưa chuyển sang lộ trình bắt đầu từ con số 0 được.");
      setBusy(false);
    }
  }

  const logoutButton = (
    <button type="button" className="plm-link-btn" disabled={busy} onClick={() => {
      logout();
      navigate("/dang-nhap", { replace: true });
    }}>
      Đăng xuất
    </button>
  );

  if (showWelcome && !luotId) {
    return (
      <div className="xg xc sl" data-theme={theme}>
        <div className="cb-assess-wrap">
          <section className="plm-welcome" aria-labelledby="plm-welcome-title">
            <div className="plm-welcome__head">
              <img src={xiangFace} alt="" />
              <h1 id="plm-welcome-title">Đánh giá đầu vào</h1>
            </div>
            <p className="plm-welcome__sub">
              Làm bài khảo sát để tìm cấp HSK phù hợp và biết kỹ năng nào cần ôn thêm.
            </p>
            <p className="plm-welcome__hint">
              Nếu chưa biết đáp án, hãy chọn <strong>Chưa biết</strong> để sang câu tiếp theo.
            </p>
            {error && <p className="plm-welcome__err" role="alert">{error}</p>}
            <div className="plm-welcome__acts">
              <button type="button" className="xc-btn" disabled={busy} onClick={handleStartTest}>
                {busy ? "Đang mở bài…" : "Bắt đầu khảo sát"} <Icon name="arrow" size={16} />
              </button>
              <button type="button" className="xc-btn xc-btn--plain" disabled={busy} onClick={handleSkipSurvey}>
                Bỏ qua khảo sát – Bắt đầu từ HSK 1
              </button>
              {logoutButton}
            </div>
          </section>
        </div>
      </div>
    );
  }

  if (analyzingFinal) {
    return (
      <div className="xg xc sl" data-theme={theme}>
        <div className="cb-assess-wrap">
          <section className="cb-spinner-card" role="status" aria-live="polite">
            <div className="cb-spinner-ring" aria-hidden="true">
              <img src={xiangFace} alt="" />
            </div>
            <h1>Đang phân tích kết quả khảo sát của bạn…</h1>
            <p className="xc-muted">
              Hệ thống đang đối chiếu các câu đã trả lời và các câu chưa biết để xác định trình độ HSK cùng lộ trình bài ôn phù hợp nhất.
            </p>

            <ul className="cb-stage-list">
              {RESULT_STEPS.map((txt, idx) => {
                const done = idx < scanStage;
                const active = idx === scanStage && !analyzeErr;
                return (
                  <li
                    key={txt}
                    className={`cb-stage-item${done ? " is-done" : active ? " is-active" : ""}`}
                  >
                    <span className="cb-stage-dot">{done ? <Icon name="check" size={14} /> : idx + 1}</span>
                    <span>{txt}</span>
                  </li>
                );
              })}
            </ul>

            {analyzeErr && (
              <div className="plm-err-box">
                <p role="alert">{analyzeErr}</p>
                <div className="plm-err-acts">
                  <button
                    type="button"
                    className="xc-btn"
                    onClick={() => runFinalAnalysis(luotId, true)}
                  >
                    Thử phân tích lại
                  </button>
                </div>
              </div>
            )}
            {logoutButton}
          </section>
        </div>
      </div>
    );
  }

  if (loading || !step) {
    return (
      <div className="xg xc sl" data-theme={theme}>
        <div className="cb-assess-wrap">
          <section className="cb-spinner-card">
            {error ? (
              <>
                <span className="plm-err-ico" aria-hidden="true">
                  <Icon name="alert" size={28} />
                </span>
                <h1>Chưa mở được bài đánh giá</h1>
                <p role="alert">{error}</p>
                <div className="plm-err-acts">
                  <button
                    type="button"
                    className="xc-btn"
                    onClick={() => setReloadTick((k) => k + 1)}
                  >
                    Thử lại
                  </button>
                  {logoutButton}
                </div>
              </>
            ) : (
              <>
                <div className="cb-spinner-ring" aria-hidden="true">
                  <img src={xiangFace} alt="" />
                </div>
                <p className="xc-muted">Đang mở bài đánh giá trình độ HSK…</p>
              </>
            )}
          </section>
        </div>
      </div>
    );
  }

  const q = step.cau_hoi;
  const total = step.tong_so_cau || 11;
  const pct = Math.round(((step.thu_tu - 1) * 100) / total);
  const hasAnswer = CHOICE.includes(q.dang) ? pick != null : Boolean(text.trim());

  return (
    <div className="xg xc sl" data-theme={theme}>
      <div className="cb-assess-wrap">
        <header className="cb-assess-top">
          <div className="cb-assess-top__meta">
            <strong>{step.la_retest ? `Kiểm tra xác nhận nền HSK ${step.cap_retest_thu_tu}` : "Đánh giá trình độ đầu vào"}</strong>
            <span className="wm-pill wm-pill--skill">
              {step.la_retest ? `Xác nhận nền · ` : ""}Câu {step.thu_tu}/{total}
              {step.cap_hien_thi ? ` · ${step.cap_hien_thi}` : ""} · {SKILL[step.ky_nang] || step.ky_nang}
            </span>
            {logoutButton}
          </div>
          <div
            className="cb-progress-bar"
            role="progressbar"
            aria-valuemin={1}
            aria-valuemax={total}
            aria-valuenow={step.thu_tu}
          >
            <i style={{ width: `${Math.max(8, pct)}%` }} />
          </div>
        </header>

        <main className="wm-workspace">
          <h1>
            {q.cau_hoi_ngan || (q.dang === "dich_cau"
              ? q.tep_audio
                ? "Nghe và gõ nghĩa câu vừa nghe bằng tiếng Việt"
                : "Gõ nghĩa câu tiếng Trung sau bằng tiếng Việt"
              : q.dang === "dien_chu"
                ? "Gõ nghĩa tiếng Việt của từ sau"
                : instruction(q, step.ky_nang))}
          </h1>

          {notice && <p className="plm-note" role="status">{notice}</p>}
          {error && <p role="alert">{error}</p>}

          {q.tep_audio && (
            <div className="plm-audio-bar">
              <audio
                key={q.id}
                className="sl-audio"
                controls
                src={mediaUrl(q.tep_audio)}
                onError={() => setBrokenAudioId(q.id)}
              />
              {/* Chỉ hiện khi thẻ audio báo lỗi tải/phát; máy chủ vẫn tự kiểm tra tệp trước khi nhận */}
              {brokenAudioId === q.id && (
                <button type="button" className="plm-link-btn" onClick={handleReportAudio} disabled={busy}>
                  Báo lỗi âm thanh
                </button>
              )}
            </div>
          )}

          {((q.noi_dung && !isPieceList(q.noi_dung)) || q.tep_hinh) && (
            <div className={`sl-stem${q.noi_dung && !LATIN.test(q.noi_dung) && q.noi_dung.length <= 4 ? " sl-stem--word" : ""}`}>
              {q.tep_hinh && <img src={mediaUrl(q.tep_hinh)} alt={q.mo_ta_hinh || ""} />}
              {q.noi_dung && !isPieceList(q.noi_dung) && (
                LATIN.test(q.noi_dung) ? <p>{q.noi_dung}</p> : <HanziText text={q.noi_dung} pinyin={q.pinyin} />
              )}
            </div>
          )}

          {CHOICE.includes(q.dang) ? (
            <div
              className={`sl-opts${step.phuong_an.some((o) => o.tep_hinh) ? " sl-opts--img" : ""}`}
              role="radiogroup"
              aria-label="Phương án trả lời"
            >
              {step.phuong_an.map((o, i) => (
                <button
                  key={o.id}
                  type="button"
                  role="radio"
                  aria-checked={o.id === pick}
                  className={`sl-opt${o.id === pick ? " is-picked" : ""}`}
                  disabled={busy}
                  onClick={() => setPick(o.id)}
                >
                  <kbd>{i + 1}</kbd>
                  <Option option={o} />
                </button>
              ))}
            </div>
          ) : q.dang === "sap_xep" && step.phuong_an?.length ? (
            <SentenceBuilder
              key={q.id}
              pieces={step.phuong_an}
              extra={[]}
              prompt={q.nghia_cau}
              value={text}
              onChange={setText}
              disabled={busy}
              answered={null}
            />
          ) : (
            <div className="wm-editor">
              <div className="wm-editor__bar">
                <span>{q.cau_hoi_ngan ? "Câu trả lời của bạn" : q.dang === "dien_chu" ? "Nghĩa tiếng Việt của bạn" : "Bản dịch tiếng Việt của bạn"}</span>
                <span className="wm-editor__hint">
                  {q.dang === "dien_chu" ? "Ngắn gọn, đúng ý chính" : "Viết theo ý hiểu tự nhiên"}
                </span>
              </div>
              <textarea
                placeholder={
                  q.cau_hoi_ngan ? "Nhập câu trả lời ngắn…" : q.dang === "dien_chu"
                    ? "Nhập nghĩa tiếng Việt của từ trên…"
                    : "Nhập nghĩa tiếng Việt của câu trên…"
                }
                value={text}
                disabled={busy}
                maxLength={500}
                onChange={(e) => setText(e.target.value)}
              />
              <div className="wm-editor__foot">
                <span>{countWords(text)} từ</span>
                <span>{text.length}/500 ký tự</span>
              </div>
            </div>
          )}

          <div className="wm-actions">
            <button
              type="button"
              className="xc-btn xc-btn--plain xc-btn--sm"
              onClick={() => sendStep(true)}
              disabled={busy}
            >
              Chưa biết
            </button>
            <div className="wm-actions__right">
              <button
                type="button"
                className="xc-btn"
                onClick={() => sendStep(false)}
                disabled={busy || !hasAnswer}
              >
                {step.thu_tu === total ? "Hoàn tất đánh giá" : "Câu tiếp theo"} <Icon name="arrow" />
              </button>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
