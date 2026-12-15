import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import xiangFace from "../../../assets/images/xiang/home/xiang_face.webp";
import "../../../layouts/staffShell.css";
import HanziText from "../../../shared/components/HanziText.jsx";
import Icon from "../../../shared/components/Icon.jsx";
import { CHOICE, LATIN, Option, SKILL, pickMessages } from "../../../shared/components/LessonParts.jsx";
import SentenceBuilder, { isPieceList, pickDistractors } from "../../../shared/components/SentenceBuilder.jsx";
import { useTheme } from "../../../shared/hooks/useTheme.js";
import { mediaUrl } from "../../../shared/utils/format.js";
import XiangChat from "../../ai_tutor/components/XiangChat.jsx";
import "../../ai_tutor/styles/xiangChat.css";
import { useAuth } from "../../auth/context/AuthContext.jsx";
import "../../../shared/styles/catalog.css";
import "../../mock_test/styles/mockTest.css";
import { abandonSkip, askSkipXiang, getSkip, saveSkipAnswer, submitSkip } from "../api/practiceApi.js";
import "../styles/practice.css";
import "../styles/skipTest.css";
import { skillSlug } from "../utils/skills.js";

function stemOf(q) {
  if (q.dang === "dung_sai") return "Đúng hay sai?";
  if (q.dang === "dien_chu") return "Điền vào chỗ trống";
  if (q.dang === "sap_xep") return "Sắp xếp thành câu đúng";
  return "Chọn đáp án đúng";
}

function answered(item) {
  return item.tra_loi?.phuong_an_chon_id != null || !!item.tra_loi?.van_ban;
}

// Nhãn theo loại kiểm tra: Vượt đến chủ đề / Bắt đầu cấp / Vượt chặng (mục 4.2)
function kindText(data) {
  const t = data.chu_de;
  if (data.loai === "bat_dau_cap") {
    return { tag: `Bắt đầu ${t.ten_cap_do}`, meta: "Kiểm tra bắt đầu cấp", resume: "Kiểm tra bắt đầu cấp",
      pass: "Đạt bài kiểm tra", gain: "Kết quả kiểm tra đã được ghi nhận.", need: "để đạt bài kiểm tra" };
  }
  if (data.loai === "vuot_chang") {
    return { tag: `Vượt cấp ${t.ten_cap_do}`, meta: "Kiểm tra vượt cấp", resume: "Làm kiểm tra vượt cấp",
      pass: "Đạt bài kiểm tra", gain: "Kết quả kiểm tra đã được ghi nhận.", need: "để đạt bài kiểm tra" };
  }
  return { tag: `Vượt tới ${t.ten}`, meta: "Kiểm tra vượt", resume: "Vượt tới chủ đề này", pass: "Vượt thành công!",
    gain: `Đã mở "${t.ten}". Các chủ đề trước được đánh dấu Đã vượt.`, need: "để vượt" };
}

// Kiểm tra "Vượt đến chủ đề", "Bắt đầu cấp", "Vượt chặng" (mục 4.2): giấu đáp án đến khi nộp, không tốn năng lượng
export default function SkipTestPage() {
  const { luotId } = useParams();
  const { token } = useAuth();
  const navigate = useNavigate();
  const [theme] = useTheme();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [index, setIndex] = useState(0);
  const [busy, setBusy] = useState(false);
  const [dialog, setDialog] = useState(null); // "exit" | "submit"
  const [abandonError, setAbandonError] = useState("");
  const [chatQ, setChatQ] = useState(null); // cau_hoi_id đang hỏi Xiang (chỉ sau khi nộp)
  const saveQueueRef = useRef(Promise.resolve());
  const saveSeqByQRef = useRef({});
  const lastSaveFailedRef = useRef(false);
  const textInputRef = useRef(null);

  const load = useCallback((signal) => getSkip(token, luotId, signal).then((d) => {
    setData(d);
    if (d.trang_thai === "dang_lam") setIndex(Math.max(0, d.cau_hoi.findIndex((i) => !answered(i))));
  }), [token, luotId]);

  useEffect(() => {
    const controller = new AbortController();
    saveQueueRef.current = Promise.resolve();
    saveSeqByQRef.current = {};
    lastSaveFailedRef.current = false;
    setData(null);
    setError("");
    setDialog(null);
    setAbandonError("");
    setChatQ(null);
    load(controller.signal).catch((err) => err?.name !== "AbortError" && setError(err?.message || "Không tải được bài kiểm tra"));
    return () => controller.abort();
  }, [load]);

  useEffect(() => {
    if (!dialog) return undefined;
    const onKey = (e) => {
      if (e.key === "Escape" && !busy) setDialog(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [dialog, busy]);

  const mapUrl = data ? `/hoc-vien/on-luyen/${skillSlug(data.chu_de.ky_nang)}?cap=${data.chu_de.cap_do_id}` : "/hoc-vien/on-luyen";
  useEffect(() => {
    if (data?.trang_thai === "da_bo") navigate(mapUrl, { replace: true });
  }, [data, mapUrl, navigate]);

  const items = data?.cau_hoi ?? [];
  const current = items[index];
  const doneCount = items.filter(answered).length;

  function choose(body, targetItem = current, targetIdx = index) {
    if (!targetItem || data?.trang_thai !== "dang_lam") return Promise.resolve();
    const qId = targetItem.cau_hoi.id;
    const before = targetItem.tra_loi;
    const seq = (saveSeqByQRef.current[qId] || 0) + 1;
    saveSeqByQRef.current[qId] = seq;
    setData((d) => (d ? { ...d, cau_hoi: d.cau_hoi.map((i, n) => (n === targetIdx ? { ...i, tra_loi: body } : i)) } : d));

    const task = saveQueueRef.current.then(async () => {
      if (saveSeqByQRef.current[qId] !== seq) return;
      try {
        await saveSkipAnswer(token, luotId, qId, body);
        if (saveSeqByQRef.current[qId] === seq) {
          lastSaveFailedRef.current = false;
          setError("");
        }
      } catch (err) {
        if (saveSeqByQRef.current[qId] === seq) {
          lastSaveFailedRef.current = true;
          setData((d) => (d ? { ...d, cau_hoi: d.cau_hoi.map((i, n) => (n === targetIdx ? { ...i, tra_loi: before } : i)) } : d));
          setError(err?.message || "Chưa lưu được câu trả lời, hãy thử lại");
        }
      }
    });
    saveQueueRef.current = task;
    return task;
  }

  function flushActiveText() {
    if (!current || !textInputRef.current) return;
    const trimmed = textInputRef.current.value.trim();
    const prev = current.tra_loi?.van_ban || "";
    if (trimmed !== prev) {
      choose({ phuong_an_chon_id: null, van_ban: trimmed || null }, current, index);
    }
  }

  async function submit() {
    if (busy) return;
    flushActiveText();
    setBusy(true);
    setError("");
    try {
      await saveQueueRef.current;
      if (lastSaveFailedRef.current) {
        setDialog(null);
        return;
      }
      const d = await submitSkip(token, luotId);
      setData(d);
      setDialog(null);
      setIndex(0);
    } catch (err) {
      setError(err?.message || "Chưa nộp được, hãy thử lại");
      setDialog(null);
    } finally {
      setBusy(false);
    }
  }

  async function abandon() {
    if (busy) return;
    setBusy(true);
    setAbandonError("");
    try {
      await abandonSkip(token, luotId);
      navigate(mapUrl);
    } catch (err) {
      setAbandonError(err?.message || "Chưa bỏ được lượt. Vui lòng thử lại.");
    } finally {
      setBusy(false);
    }
  }

  const shell = (body, footer) => (
    <div className="xg xc sl sk" data-theme={theme}>
      <div className="sl-wrap">
        <header className="sl-top">
          <button type="button" className="sl-x" aria-label="Thoát" disabled={busy} onClick={() => {
            setAbandonError("");
            if (data?.trang_thai === "dang_lam") setDialog("exit");
            else navigate(mapUrl);
          }}>
            <Icon name="x" />
          </button>
          <span className="sl-progress" role="progressbar" aria-valuemin={0} aria-valuemax={items.length || 1} aria-valuenow={doneCount}
            aria-label="Số câu đã trả lời"><i style={{ width: `${items.length ? (100 * doneCount) / items.length : 0}%` }} /></span>
          {data && <span className="sl-tag"><Icon name="bolt" size={14} /> {kindText(data).tag}</span>}
        </header>
        <main className="sl-main">{body}</main>
      </div>
      {footer}
      {dialog && (
        <div
          className="xt-dialog sl-dialog"
          role="dialog"
          aria-modal="true"
          aria-labelledby="sk-dlg"
          onClick={(e) => {
            if (e.target === e.currentTarget && !busy) setDialog(null);
          }}
        >
          <div className="xt-dialog__box">
            {dialog === "exit" ? (
              <>
                <h2 id="sk-dlg">Rời bài kiểm tra?</h2>
                <p>Câu đã chọn được giữ lại, lần sau bấm "{data && kindText(data).resume}" sẽ làm tiếp. Chưa nộp thì chưa có kết quả.</p>
                {abandonError && <p role="alert">{abandonError}</p>}
                <div className="sl-dialog__acts">
                  <button type="button" className="xc-btn xc-btn--sm" disabled={busy} onClick={() => setDialog(null)}>Làm tiếp</button>
                  <button type="button" className="xc-btn xc-btn--plain xc-btn--sm" disabled={busy} onClick={() => navigate(mapUrl)}>Thoát, giữ bài</button>
                  <button type="button" className="xc-btn xc-btn--plain xc-btn--sm" disabled={busy} onClick={abandon}>
                    {busy ? "Đang bỏ lượt…" : abandonError ? "Thử lại" : "Bỏ lượt"}
                  </button>
                </div>
              </>
            ) : (
              <>
                <h2 id="sk-dlg">Nộp bài?</h2>
                <p>{doneCount < items.length ? `Còn ${items.length - doneCount} câu chưa trả lời, câu trống tính là sai. ` : ""}Cần đúng {items.length}/{items.length} {data && kindText(data).need}.</p>
                <div className="sl-dialog__acts">
                  <button type="button" className="xc-btn xc-btn--plain xc-btn--sm" onClick={() => setDialog(null)}>Xem lại</button>
                  <button type="button" className="xc-btn xc-btn--sm" disabled={busy} onClick={submit}>{busy ? "Đang nộp..." : "Nộp bài"}</button>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );

  if (error && !data) return shell(<p role="alert">{error}</p>);
  if (!data) return shell(<p className="xc-muted">Đang tải bài kiểm tra...</p>);

  if (data.trang_thai === "da_nop" && data.ket_qua) {
    const r = data.ket_qua;
    return shell(
      <div className={`sl-done${r.dat ? " is-pass" : ""}`}>
        <span className="sl-seal hz" aria-hidden="true">{r.dat ? "过" : "再"}</span>
        <p className="sl-meta">{kindText(data).meta} · {SKILL[data.chu_de.ky_nang]} · {data.chu_de.ten_cap_do}</p>
        <h1>{r.dat ? kindText(data).pass : "Chưa đạt"}</h1>
        <p className="sl-score"><b>{r.so_dung}/{r.tong}</b> câu đúng · cần đúng {r.tong}/{r.tong}</p>
        <p className="sl-gain">
          {r.dat ? `${kindText(data).gain}${r.kn ? ` +${r.kn} điểm kinh nghiệm` : ""}`
            : "Tiến độ giữ nguyên. Mỗi bài kiểm tra vượt làm tối đa 1 lượt mỗi ngày — bạn ôn thêm câu sai rồi thử lại vào ngày mai nhé."}
        </p>
        <ol className="sk-review">
          {items.map((it) => {
            const k = it.ket_qua;
            const chosen = it.phuong_an.find((o) => o.id === it.tra_loi?.phuong_an_chon_id);
            const right = it.phuong_an.find((o) => o.id === k.dap_an_id);
            return (
              <li key={it.thu_tu} className={k.dung ? "is-ok" : "is-bad"}>
                <span className="sk-review__mark" aria-label={k.dung ? "Đúng" : "Sai"}>{k.dung ? <Icon name="check" size={16} /> : "!"}</span>
                <div>
                  <p className="sk-review__q">
                    <b>Câu {it.thu_tu}.</b>{" "}
                    {it.cau_hoi.noi_dung && (LATIN.test(it.cau_hoi.noi_dung) ? it.cau_hoi.noi_dung : <span className="hz">{it.cau_hoi.noi_dung}</span>)}
                  </p>
                  <p>Bạn chọn: <strong>{chosen ? <Option option={chosen} /> : it.tra_loi?.van_ban || "Bỏ trống"}</strong></p>
                  {!k.dung && (right || k.dap_an_chap_nhan.length > 0) && (
                    <p>Đáp án: <strong>{right ? <Option option={right} /> : <span className="hz">{k.dap_an_chap_nhan.join(" / ")}</span>}</strong></p>
                  )}
                  {k.giai_thich && <p className="sk-review__note">{k.giai_thich}</p>}
                  {k.dich_nghia && <p className="sk-review__note">{k.dich_nghia}</p>}
                  {chatQ !== it.cau_hoi.id ? (
                    <button type="button" className="xx-open sk-ask" onClick={() => setChatQ(it.cau_hoi.id)}>
                      <img src={xiangFace} alt="" />Hỏi Xiang
                    </button>
                  ) : (
                    <div className="sl-q sk-chat">
                      <XiangChat key={it.cau_hoi.id} luotId={null} cauHoiId={it.cau_hoi.id} defaultOpen onClose={() => setChatQ(null)}
                        ask={(...args) => askSkipXiang(token, luotId, { cau_hoi_id: it.cau_hoi.id, tin_nhan: pickMessages(args) })} />
                    </div>
                  )}
                </div>
              </li>
            );
          })}
        </ol>
        {r.so_dung < r.tong && <p className="sl-note">Câu sai và câu bỏ trống đã được lưu vào Sổ tay câu sai.</p>}
        <div className="sl-done__acts">
          <button type="button" className="xc-btn" onClick={() => navigate(mapUrl)}>
            Về bản đồ <Icon name="arrow" />
          </button>
        </div>
        {error && <p role="alert">{error}</p>}
      </div>
    );
  }

  if (!current) return shell(<p className="xc-muted">Không có câu hỏi.</p>);
  const q = current.cau_hoi;
  const last = index === items.length - 1;

  const footer = (
    <footer className="sl-foot">
      <div className="sl-foot__in sk-foot">
        {error && <p role="alert">{error}</p>}
        <button type="button" className="xc-btn xc-btn--plain" disabled={index === 0} onClick={() => { flushActiveText(); setIndex(index - 1); }}>Câu trước</button>
        {last
          ? <button type="button" className="xc-btn" onClick={() => { flushActiveText(); setDialog("submit"); }}>Nộp bài</button>
          : <button type="button" className="xc-btn" onClick={() => { flushActiveText(); setIndex(index + 1); }}>Câu sau</button>}
      </div>
    </footer>
  );

  return shell(
    <div className="sl-q">
      <nav className="sk-dots" aria-label="Danh sách câu">
        {items.map((it, n) => (
          <button key={it.thu_tu} type="button" className={`sk-dot${n === index ? " is-on" : ""}${answered(it) ? " is-done" : ""}`}
            aria-current={n === index ? "step" : undefined} aria-label={`Câu ${it.thu_tu}${answered(it) ? ", đã trả lời" : ""}`}
            onClick={() => { flushActiveText(); setIndex(n); }}>{it.thu_tu}</button>
        ))}
      </nav>
      <p className="sl-meta">Câu {current.thu_tu}/{items.length} · Không tốn năng lượng · Đáp án hiện sau khi nộp</p>
      <h1>{stemOf(q)}</h1>
      {current.ngu_lieu && (current.ngu_lieu.noi_dung || current.ngu_lieu.tep_hinh) && (
        <div className="sl-passage">
          {current.ngu_lieu.tep_hinh && <img src={mediaUrl(current.ngu_lieu.tep_hinh)} alt="" />}
          {current.ngu_lieu.noi_dung && <HanziText text={current.ngu_lieu.noi_dung} pinyin={current.ngu_lieu.pinyin} />}
        </div>
      )}
      {(q.tep_audio || current.ngu_lieu?.tep_audio) && <audio key={q.id} className="sl-audio" controls src={mediaUrl(q.tep_audio || current.ngu_lieu.tep_audio)} />}
      {((q.noi_dung && !isPieceList(q.noi_dung)) || q.tep_hinh) && (
        <div className={`sl-stem${q.noi_dung && !LATIN.test(q.noi_dung) && q.noi_dung.length <= 4 ? " sl-stem--word" : ""}`}>
          {q.tep_hinh && <img src={mediaUrl(q.tep_hinh)} alt={q.mo_ta_hinh || ""} />}
          {q.noi_dung && !isPieceList(q.noi_dung) && (LATIN.test(q.noi_dung) ? <p>{q.noi_dung}</p> : <HanziText text={q.noi_dung} pinyin={q.pinyin} />)}
        </div>
      )}
      {CHOICE.includes(q.dang) ? (
        <div className={`sl-opts${current.phuong_an.some((o) => o.tep_hinh) ? " sl-opts--img" : ""}`} role="radiogroup" aria-label="Phương án">
          {current.phuong_an.map((o, i) => (
            <button key={o.id} type="button" role="radio" aria-checked={o.id === current.tra_loi?.phuong_an_chon_id}
              className={`sl-opt${o.id === current.tra_loi?.phuong_an_chon_id ? " is-picked" : ""}`}
              onClick={() => choose({ phuong_an_chon_id: o.id, van_ban: null })}>
              <kbd>{i + 1}</kbd><Option option={o} />
            </button>
          ))}
        </div>
      ) : (
        q.dang === "sap_xep" && current.phuong_an?.length ? (
          <SentenceBuilder key={q.id} pieces={current.phuong_an} extra={pickDistractors(items, current)} prompt={q.nghia_cau} value={current.tra_loi?.van_ban || ""}
            onChange={(v) => choose({ phuong_an_chon_id: null, van_ban: v || null })} />
        ) : (
          <input key={q.id} ref={textInputRef} className="sl-input hz" defaultValue={current.tra_loi?.van_ban || ""} maxLength={200} aria-label="Câu trả lời"
            onBlur={(e) => e.target.value.trim() !== (current.tra_loi?.van_ban || "") && choose({ phuong_an_chon_id: null, van_ban: e.target.value.trim() || null })} />
        )
      )}
    </div>,
    footer
  );
}
