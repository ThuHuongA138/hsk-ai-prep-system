import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useRequest } from "../../../shared/api/useRequest.js";
import Icon from "../../../shared/components/Icon.jsx";
import { useAuth } from "../../auth/context/AuthContext.jsx";
import { startLesson } from "../../practice/api/practiceApi.js";
import { claimMission, getMissions, startNotebookReview } from "../api/notebookApi.js";
import "../styles/notebook.css";

const ICON = { nv_so_tay: "book", nv_on_luyen: "route", nv_thi_thu: "book" };

// Nhiệm vụ ngày (mục 4.5): làm xong → "Nhận +1 năng lượng"; đầy 5/5 thì tạm khóa, giữ quyền đến hết ngày
export default function DailyMissions({ compact = false, recoveryOnly = false, reloadKey = 0, onClaimed, onNavigate }) {
  const { token } = useAuth();
  const [key, setKey] = useState(0);
  const [busy, setBusy] = useState(null);
  const [note, setNote] = useState("");
  const navigate = useNavigate();

  // Đồng bộ giữa nhiều bản sao DailyMissions (Trang chủ / Sổ tay / Hộp thống kê) khi nhận thưởng ở bất kỳ đâu
  useEffect(() => {
    const sync = () => setKey((k) => k + 1);
    window.addEventListener("xianglingo:stats", sync);
    return () => window.removeEventListener("xianglingo:stats", sync);
  }, []);

  async function startReview(mission) {
    const lesson = mission.bai_ma_goc_id;
    setBusy(mission.ma); setNote("");
    try {
      const res = lesson ? await startLesson(token, lesson) : await startNotebookReview(token, "on_ho_tro");
      onNavigate?.();
      navigate(lesson ? `/on-luyen/bai/${res.luot_id}` : `/so-tay/on/${res.luot_id}`);
    } catch (err) {
      setNote(err?.message || "Chưa mở được lượt ôn");
      setBusy(null);
    }
  }
  const { data, error, loading } = useRequest((signal) => getMissions(token, signal), [token, key, reloadKey]);
  const missions = (data?.nhiem_vu ?? []).filter((m) =>
    m.ma !== "nv_so_tay" && (!recoveryOnly || m.ma === "nv_thi_thu"));
  const recovery = data?.hoi_nang_luong;
  const recoveryLimitReached = recovery?.da_dung >= recovery?.toi_da;

  async function claim(ma) {
    setBusy(ma); setNote("");
    try {
      const res = await claimMission(token, ma);
      const maxE = res.nang_luong_toi_da ?? data?.nang_luong_toi_da ?? 5;
      setNote(`${res.message} · năng lượng ${res.nang_luong}/${maxE}`);
      onClaimed?.(res);
      window.dispatchEvent(new Event("xianglingo:stats"));
    } catch (err) {
      setNote(err?.message || "Chưa nhận được");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className={`nb-missions${compact ? " is-compact" : ""}`}>
      <div className="nb-missions__head">
        <h2><Icon name="flame" size={18} /> Nhiệm vụ hằng ngày</h2>
        {data?.nhiem_vu && <span className="nb-energy"><Icon name="sprout" size={15} />{data.nang_luong}/{data.nang_luong_toi_da}</span>}
      </div>
      <p className="nb-missions__sub">
        Hoàn thành nhiệm vụ để nhận <b>+1 năng lượng</b>.
        {" "}Gói 5 câu mở cả khi hết năng lượng. Tự làm đúng ít nhất 4/5 câu để hồi +1.
      </p>
      {loading && !data && <p className="xc-muted">Đang tải nhiệm vụ…</p>}
      {error && <p role="alert">Không tải được nhiệm vụ.</p>}
      {!loading && !error && data && !recovery && missions.length === 0 && (
        <p className="xc-muted">Hôm nay chưa có nhiệm vụ nào.</p>
      )}
      <ul>
        {recovery && (
          <li>
            <span className="nb-mi" aria-hidden="true"><Icon name="book" size={18} /></span>
            <span className="nb-mt">
              <b>Ôn 5 câu củng cố điểm yếu <small className="nb-plus">(+1)</small></b>
              <small>{recovery.da_dung}/{recovery.toi_da} lượt hồi năng lượng hôm nay</small>
            </span>
            <button type="button" className="xc-btn xc-btn--plain xc-btn--sm"
              disabled={busy === "nv_so_tay" || recoveryLimitReached} onClick={() => startReview({ ma: "nv_so_tay" })}>
              {recoveryLimitReached ? "Hết lượt hôm nay" : "Ôn ngay"}
            </button>
          </li>
        )}
        {missions.map((m) => {
          const full = data.nang_luong >= data.nang_luong_toi_da;
          const pct = m.can > 0 ? Math.min(100, (100 * m.da_lam) / m.can) : 0;
          return (
            <li key={m.ma} className={m.da_nhan ? "is-claimed" : m.xong ? "is-ready" : ""}>
              <span className="nb-mi" aria-hidden="true"><Icon name={ICON[m.ma]} size={18} /></span>
              <span className="nb-mt">
                <b>{m.ten} <small className="nb-plus">(+1)</small></b>
                <span className="nb-bar" role="progressbar" aria-valuemin={0} aria-valuemax={m.can} aria-valuenow={m.da_lam}
                  aria-label={m.ten}><i style={{ width: `${pct}%` }} /></span>
                <small>{m.da_lam}/{m.can}{m.ghi_chu ? ` · ${m.ghi_chu}` : ""}</small>
              </span>
              {m.da_nhan ? <span className="nb-done"><Icon name="check" size={16} />Đã nhận</span>
                : m.xong ? (
                  <button type="button" className="xc-btn xc-btn--sm" disabled={busy === m.ma || full}
                    title={full ? "Năng lượng đang đầy, quyền nhận giữ đến hết hôm nay" : undefined} onClick={() => claim(m.ma)}>
                    {full ? `Đầy ${data.nang_luong_toi_da}/${data.nang_luong_toi_da}` : "Nhận +1"}
                  </button>
                ) : m.bai_ma_goc_id ? (
                  <button type="button" className="xc-btn xc-btn--plain xc-btn--sm" disabled={busy === m.ma} onClick={() => startReview(m)}>
                    {m.nut}
                  </button>
                ) : <Link className="xc-btn xc-btn--plain xc-btn--sm" to={m.duong_dan} onClick={onNavigate}>{m.nut}</Link>}
            </li>
          );
        })}
      </ul>
      {note && <p className="nb-note" role="status">{note}</p>}
    </div>
  );
}
