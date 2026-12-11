import { useEffect, useState } from "react";

import Icon from "../../../shared/components/Icon.jsx";
import { RANKS, rankOf } from "../../../shared/utils/rank.js";
import { useAuth } from "../../auth/context/AuthContext.jsx";
import MyReports from "../../reports/components/MyReports.jsx";
import { changePassword, getProfile, saveName } from "../api/profileApi.js";
import LevelUpDialog from "../components/LevelUpDialog.jsx";
import RankBadge from "../components/RankBadge.jsx";
import "../styles/profile.css";

// Cá nhân: quản lý tài khoản và danh hiệu điểm kinh nghiệm.
const day = (v) => (v ? new Date(v).toLocaleDateString("vi-VN") : "");

function Note({ msg }) {
  if (!msg) return null;
  return (
    <p className={`pf-note ${msg.ok ? "is-ok" : "is-err"}`} role={msg.ok ? "status" : "alert"}>
      {msg.ok && <Icon name="check" size={14} />}
      <span>{msg.text}</span>
    </p>
  );
}

function NameRow({ token, user, login, value, onSaved }) {
  const [name, setName] = useState(value);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);
  useEffect(() => { setName(value); }, [value]);
  const changed = name.trim() && name.trim() !== value;
  async function submit(e) {
    e.preventDefault();
    setBusy(true); setMsg(null);
    try {
      const res = await saveName(token, name);
      onSaved(res.ho_ten);
      setName(res.ho_ten);
      login({ access_token: token, user: { ...user, ho_ten: res.ho_ten } });
      setMsg({ ok: true, text: "Đã lưu họ tên" });
    } catch (err) { setMsg({ ok: false, text: err.message }); } finally { setBusy(false); }
  }
  return (
    <form className="pf-field" onSubmit={submit}>
      <label htmlFor="pf-name">Họ tên</label>
      <div className="pf-inline">
        <input id="pf-name" value={name} maxLength={100} onChange={(e) => setName(e.target.value)} autoComplete="name" />
        <button type="submit" className="pf-btn" disabled={!changed || busy}>{busy ? "Đang lưu..." : "Lưu"}</button>
      </div>
      <Note msg={msg} />
    </form>
  );
}

function PasswordForm({ token, onToken }) {
  const [open, setOpen] = useState(false);
  const [f, setF] = useState({ cu: "", moi: "", lai: "" });
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);
  async function submit(e) {
    e.preventDefault();
    if (f.moi !== f.lai) { setMsg({ ok: false, text: "Nhập lại mật khẩu mới chưa khớp" }); return; }
    setBusy(true); setMsg(null);
    try {
      const res = await changePassword(token, f.cu, f.moi);
      // Đổi mật khẩu thu hồi mọi phiên cũ; máy chủ cấp token mới cho thiết bị đang dùng
      if (res?.access_token) onToken?.(res.access_token);
      setF({ cu: "", moi: "", lai: "" });
      setOpen(false);
      setMsg({ ok: true, text: "Đã đổi mật khẩu" });
    } catch (err) { setMsg({ ok: false, text: err.message }); } finally { setBusy(false); }
  }
  if (!open) {
    return (
      <div className="pf-field">
        <span className="pf-label">Mật khẩu</span>
        <div className="pf-inline"><span className="pf-value">••••••••</span>
          <button type="button" className="pf-btn pf-btn--plain" onClick={() => { setOpen(true); setMsg(null); }}>Đổi mật khẩu</button></div>
        <Note msg={msg} />
      </div>
    );
  }
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  return (
    <form className="pf-field pf-pass" onSubmit={submit}>
      <span className="pf-label">Đổi mật khẩu</span>
      <input type="password" placeholder="Mật khẩu hiện tại" value={f.cu} onChange={set("cu")} autoComplete="current-password" required aria-label="Mật khẩu hiện tại" />
      <input type="password" placeholder="Mật khẩu mới (từ 8 ký tự, có chữ và số)" value={f.moi} onChange={set("moi")} autoComplete="new-password" required aria-label="Mật khẩu mới" />
      <input type="password" placeholder="Nhập lại mật khẩu mới" value={f.lai} onChange={set("lai")} autoComplete="new-password" required aria-label="Nhập lại mật khẩu mới" />
      <div className="pf-inline">
        <button type="submit" className="pf-btn" disabled={busy}>{busy ? "Đang đổi..." : "Đổi mật khẩu"}</button>
        <button type="button" className="pf-btn pf-btn--plain" onClick={() => { setOpen(false); setF({ cu: "", moi: "", lai: "" }); setMsg(null); }}>Hủy</button>
      </div>
      <Note msg={msg} />
    </form>
  );
}

export default function ProfilePage() {
  const { token, user, login } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [reloadTick, setReloadTick] = useState(0);
  const [name, setName] = useState("");
  const [replay, setReplay] = useState(false);
  const [barIn, setBarIn] = useState(false);

  useEffect(() => {
    const c = new AbortController();
    setError("");
    getProfile(token, c.signal)
      .then((d) => {
        if (c.signal.aborted) return;
        setData(d);
        setName(d.ho_ten);
        requestAnimationFrame(() => setBarIn(true));
      })
      .catch((e) => {
        if (c.signal.aborted || e?.name === "AbortError") return;
        setError(e.message || "Không tải được hồ sơ");
      });
    return () => c.abort();
  }, [token, reloadTick]);

  if (error) {
    return (
      <section className="pf">
        <div className="pf-card" role="alert">
          <p className="pf-note is-err">{error}</p>
          <div>
            <button type="button" className="pf-btn pf-btn--plain" onClick={() => setReloadTick((k) => k + 1)}>
              Thử lại
            </button>
          </div>
        </div>
      </section>
    );
  }
  if (!data) return <section className="pf"><p className="pf-muted">Đang tải...</p></section>;
  const rank = rankOf(data.kn);

  return (
    <section className="pf">
      <div className="pf-hero">
        <button type="button" className="pf-hero__badge" onClick={() => setReplay(true)} title="Xem lại hiệu ứng danh hiệu">
          <RankBadge bac={rank.bac} size={132} title={rank.ten} />
        </button>
        <div className="pf-hero__main">
          <h1>{name}</h1>
          <p className="pf-hero__rank"><span>Bậc {rank.bac}/{RANKS.length}</span> <em className="hz">{rank.zh}</em> {rank.ten}</p>
          <p className="pf-muted">Tham gia từ {day(data.tham_gia_luc)}</p>
          <div className="pf-progress">
            <div className="pf-progress__bar"><span style={{ width: barIn ? `${Math.round(rank.ti_le * 100)}%` : 0 }} /></div>
            <small>{rank.next ? <>Còn <b>{rank.con_thieu}</b> điểm kinh nghiệm để lên <b>{rank.next.ten}</b></> : "Bạn đã đạt danh hiệu cao nhất"}</small>
          </div>
        </div>
        <div className="pf-hero__stats">
          <div><Icon name="bolt" size={20} /><b>{data.kn}</b><small>điểm kinh nghiệm</small></div>
          <div><Icon name="flame" size={20} /><b>{data.chuoi_ngay}</b><small>ngày liên tiếp</small></div>
        </div>
      </div>

      <div className="pf-card">
        <h2>Lộ trình danh hiệu</h2>
        <ol className="pf-road">
          {RANKS.map((r, i) => {
            const reached = data.kn >= r.min;
            return (
              <li key={r.ten} className={`${reached ? "is-done" : ""}${i + 1 === rank.bac ? " is-current" : ""}`}>
                <RankBadge bac={i + 1} size={64} locked={!reached} still={i + 1 !== rank.bac}
                  title={reached ? r.ten : `${r.ten}: cần ${r.min} điểm kinh nghiệm (còn ${r.min - data.kn})`} />
                <b className="hz">{r.zh}</b>
                <strong>{r.ten}</strong>
                <small>{r.min.toLocaleString("vi-VN")} điểm kinh nghiệm</small>
              </li>
            );
          })}
        </ol>
        <div className="pf-xp-box">
          <b className="pf-xp-box__title">Bảng cách tính điểm kinh nghiệm:</b>
          <div>• Hoàn thành 1 bài ôn luyện thường (đúng hết các câu, lần đầu đạt): <b>+10 điểm kinh nghiệm</b></div>
          <div>• Hoàn thành bài Kiểm tra cuối chủ đề (10/10 câu, lần đầu đạt): <b>+20 điểm kinh nghiệm</b></div>
          <div>• Đạt bài Thi vượt chủ đề (10/10 câu, lần đầu mỗi chủ đề): <b>+20 điểm kinh nghiệm</b></div>
          <div>• Củng cố thành công 1 câu trong Sổ tay câu sai sang trạng thái Đã củng cố: <b>+1 điểm kinh nghiệm</b></div>
          <div className="pf-muted pf-xp-box__foot">
            Mỗi bài hoặc mốc chỉ thưởng điểm kinh nghiệm ở lần đạt đầu tiên. Ôn lại bài đã đạt được miễn năng lượng.
          </div>
        </div>
      </div>

      <div className="pf-card">
        <h2>Tài khoản</h2>
        <NameRow token={token} user={user} login={login} value={name} onSaved={setName} />
        <div className="pf-field">
          <span className="pf-label">Email</span>
          <div className="pf-inline"><span className="pf-value">{data.email}</span>
            <span className={`pf-tag${data.email_da_xac_minh ? " is-ok" : ""}`}>{data.email_da_xac_minh ? "Đã xác minh" : "Chưa xác minh"}</span></div>
        </div>
        <div className="pf-field">
          <span className="pf-label">Đăng nhập Google</span>
          <span className="pf-value">{data.lien_ket_google ? "Đã liên kết" : "Chưa liên kết"}</span>
        </div>
        {data.co_mat_khau
          ? <PasswordForm token={token} onToken={(t) => login({ access_token: t, user })} />
          : <div className="pf-field"><span className="pf-label">Mật khẩu</span><span className="pf-value pf-muted">Tài khoản đăng nhập bằng Google, không dùng mật khẩu</span></div>}
      </div>
      <MyReports />
      {replay && <LevelUpDialog rank={rank} onClose={() => setReplay(false)} />}
    </section>
  );
}
