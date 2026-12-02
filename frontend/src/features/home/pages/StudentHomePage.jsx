/**
 * Trang chủ Học viên (`/hoc-vien`) — Top-Navbar Study Studio:
 * - Đúng 3 khối chính rõ trọng tâm thị giác:
 *   (1) Khối Tiêu điểm Hôm nay nền xanh ngọc thương hiệu + 1 nút hành động chính duy nhất,
 *   (2) Dải 4 kỹ năng HSK kèm chữ Hán (词 / 听 / 读 / 写),
 *   (3) Hàng dưới 2 cột: Điểm cần bù ưu tiên | Nhiệm vụ hằng ngày & Lối tắt Sổ tay / Thi thử.
 */
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import xiangFace from "../../../assets/images/xiang/home/xiang_face.webp";
import { useRequest } from "../../../shared/api/useRequest.js";
import Icon from "../../../shared/components/Icon.jsx";
import { useAuth } from "../../auth/context/AuthContext.jsx";
import "../../../shared/styles/catalog.css";
import { startNotebookReview } from "../../notebook/api/notebookApi.js";
import DailyMissions from "../../notebook/components/DailyMissions.jsx";
import { getPersonalDashboard, startLesson } from "../../practice/api/practiceApi.js";
import { skillSlug } from "../../practice/utils/skills.js";
import "../styles/studentDashboard.css";

const firstName = (name) => (name || "").trim().split(/\s+/).pop() || "bạn";

const WEAK_TYPE_LABEL = {
  loi_kien_thuc: "Lỗi lặp lại",
  can_goi_y: "Cần củng cố tự chủ",
  khao_sat_dau_vao: "Tín hiệu đầu vào",
};

const SKILL_HZ = { tu_vung: "词", nghe: "听", doc: "读", viet: "写" };

export default function StudentHomePage() {
  const { user, token } = useAuth();
  const navigate = useNavigate();
  const { data: dash, error, loading } = useRequest((signal) => getPersonalDashboard(token, signal), [token]);
  const [busyLessonId, setBusyLessonId] = useState(null);
  const [busyReview, setBusyReview] = useState(false);
  const [actionErr, setActionErr] = useState("");

  async function openLessonByItem(item) {
    if (!item || busyLessonId != null) return;
    if (item.luot_dang_lam) {
      navigate(`/on-luyen/bai/${item.luot_dang_lam}`);
      return;
    }
    setBusyLessonId(item.ma_goc_id);
    setActionErr("");
    try {
      const res = await startLesson(token, item.ma_goc_id);
      navigate(`/on-luyen/bai/${res.luot_id}`);
    } catch (err) {
      setActionErr(err?.message || "Chưa mở được bài học này");
      setBusyLessonId(null);
    }
  }

  async function handleQuickNotebookReview() {
    if (busyReview) return;
    setBusyReview(true);
    setActionErr("");
    try {
      const res = await startNotebookReview(token);
      navigate(`/so-tay/on/${res.luot_id}`);
    } catch (err) {
      setActionErr(err?.message || "Chưa mở được lượt ôn Sổ tay");
      setBusyReview(false);
    }
  }

  const trinhDo = dash?.trinh_do_hien_tai;
  const allLevels = dash?.muc_tieu?.danh_sach_cap ?? [];
  const todayLesson = dash?.bai_hom_nay;
  const profile = dash?.ho_so_nang_luc;
  const aiInsights = profile?.nhan_dinh_ai ?? [];
  const skillCards = profile?.ky_nang_4_chieu ?? [];
  const weakSpots = profile?.diem_can_cai_thien ?? [];
  const strengths = profile?.diem_manh ?? [];
  const placement = dash?.dau_vao_gan_nhat;
  const notebook = dash?.so_tay;
  const openExam = dash?.luot_thi_dang_lam;
  const name = firstName(user?.ho_ten);
  const currentOrder = trinhDo?.thu_tu || 1;

  return (
    <section className="xc sh">
      {openExam && (
        <div className="sd-alert-exam">
          <div className="sd-alert-exam__info">
            <Icon name="timer" size={18} />
            <span>
              <b>Đang có bài Thi thử chưa nộp</b> · còn khoảng{" "}
              {Math.max(1, Math.ceil(openExam.con_lai_giay / 60))} phút.
            </span>
          </div>
          <Link className="xc-btn xc-btn--plain xc-btn--sm" to={`/thi-thu/lam-bai/${openExam.luot_id}`}>
            Quay lại phòng thi <Icon name="arrow" size={16} />
          </Link>
        </div>
      )}

      {/* KHỐI 1: HERO TIÊU ĐIỂM HÔM NAY (TRỌNG TÂM THỊ GIÁC XANH NGỌC SÂU) */}
      <article className="sd-hero">
        <div className="sd-hero__top">
          <div className="sd-hero__intro">
            <span className="sd-hero__eyebrow">
              <Icon name="spark" size={14} />
              {trinhDo ? `Trình độ ${trinhDo.ten} · Lộ trình cá nhân` : "Lộ trình cá nhân hóa"}
            </span>
            <h1>
              {trinhDo ? `Chào ${name}, tiếp tục ${trinhDo.ten} hôm nay` : `Chào ${name}, cùng bắt đầu hôm nay`}
            </h1>

            {allLevels.length > 0 && (
              <div className="sd-level-bar" role="list" aria-label="Tiến độ 4 cấp HSK">
                {allLevels.map((lv) => {
                  const isCurrent = lv.thu_tu === currentOrder;
                  const isReached = lv.thu_tu <= currentOrder;
                  const cls = isCurrent ? " is-current" : isReached ? " is-unlocked" : " is-locked";
                  return (
                    <span key={lv.id} role="listitem" className={`sd-lv-pill${cls}`}>
                      <b>{lv.ten}</b>
                      <small>{isCurrent ? "Đang học" : isReached ? "Đã mở" : "Khóa"}</small>
                    </span>
                  );
                })}
                {trinhDo?.cap_tiep_theo && (
                  <Link className="sd-hero__link" to="/hoc-vien/on-luyen">
                    Cách lên {trinhDo.cap_tiep_theo} →
                  </Link>
                )}
              </div>
            )}
          </div>

          <img className="sd-hero__masc" src={xiangFace} alt="" />
        </div>

        {loading && <p className="sd-hero__loading">Đang tổng hợp lộ trình ưu tiên của bạn…</p>}
        {error && <p role="alert">{error}</p>}
        {actionErr && <p role="alert">{actionErr}</p>}

        {todayLesson ? (
          <div className="sd-focus">
            <div className="sd-focus__info">
              <span className="sd-focus__badge">{todayLesson.nhan_uu_tien}</span>
              <strong className="sd-focus__title">
                {todayLesson.ten_cap} · {todayLesson.ten_ky_nang} — {todayLesson.ten_bai}
                {todayLesson.ten_thua ? ` (${todayLesson.ten_thua})` : ""}
              </strong>
              <span className="sd-focus__desc">{todayLesson.ly_do}</span>
            </div>
            <button
              type="button"
              className="sd-cta"
              disabled={busyLessonId != null}
              onClick={() => openLessonByItem(todayLesson)}
            >
              {busyLessonId === todayLesson.ma_goc_id
                ? "Đang mở bài…"
                : todayLesson.trang_thai === "dang_lam"
                  ? "Làm tiếp bài dở"
                  : "Học ngay bài ưu tiên"}{" "}
              <Icon name="arrow" size={18} />
            </button>
          </div>
        ) : !loading ? (
          <div className="sd-focus">
            <div className="sd-focus__info">
              <strong className="sd-focus__title">Chọn một kỹ năng để tiếp tục lộ trình {trinhDo?.ten || "HSK 1"}</strong>
            </div>
            <Link className="sd-cta" to="/hoc-vien/on-luyen">
              Mở bản đồ ôn luyện <Icon name="arrow" size={18} />
            </Link>
          </div>
        ) : null}
      </article>

      {/* KHỐI 2: DẢI 4 KỸ NĂNG HSK KÈM CHỮ HÁN */}
      {skillCards.length > 0 && (
        <div className="sd-skill-grid" aria-label="Tổng quan 4 kỹ năng HSK">
          {skillCards.map((sk) => {
            const isWeak = sk.trang_thai_nhan === "Cần ưu tiên bù";
            const slug = skillSlug(sk.ky_nang);
            return (
              <Link
                key={sk.ky_nang}
                to={`/hoc-vien/on-luyen/${slug}`}
                className={`sd-skill-card sk-${slug}${isWeak ? " sd-skill-card--weak" : ""}`}
              >
                <div className="sd-skill-card__head">
                  <span className="sd-skill-card__hz hz" aria-hidden="true">
                    {SKILL_HZ[sk.ky_nang] || "汉"}
                  </span>
                  <div className="sd-skill-card__meta">
                    <strong>{sk.ten_ky_nang}</strong>
                    <small>{sk.trang_thai_nhan}</small>
                  </div>
                  <span className="sd-skill-card__pct">
                    {sk.ty_le_vung != null ? `${sk.ty_le_vung}%` : "—"}
                  </span>
                </div>
                <div className="sd-skill-card__bar" aria-hidden="true">
                  <i style={{ width: `${sk.ty_le_vung != null ? Math.max(8, sk.ty_le_vung) : 0}%` }} />
                </div>
              </Link>
            );
          })}
        </div>
      )}

      {/* KHỐI 3: HÀNG DƯỚI 2 CỘT (ĐIỂM CẦN BÙ ƯU TIÊN | NHIỆM VỤ & LỐI TẮT) */}
      <div className="sh-lower">
        {dash && (
          <article className="sd-section-card">
            <div className="sd-section-head">
              <div className="sd-section-head__title">
                <Icon name="spark" size={18} />
                <h2>Điểm cần bù ưu tiên</h2>
              </div>
              {placement && (
                <Link className="sh-link" to={`/danh-gia-dau-vao/ket-qua/${placement.luot_id}`}>
                  Biên bản đánh giá gốc →
                </Link>
              )}
            </div>

            {aiInsights.length > 0 && (
              <ul className="sd-insights">
                {aiInsights.slice(0, 2).map((ins) => (
                  <li key={ins.thu_tu} className="sd-insight">
                    <b>
                      {ins.ten_ky_nang}
                      {ins.ten_nhom ? ` · ${ins.ten_nhom}` : ""}
                    </b>
                    <p className="sd-insight__body">{ins.noi_dung}</p>
                  </li>
                ))}
              </ul>
            )}

            {weakSpots.length > 0 ? (
              <ul className="sd-weak-list">
                {weakSpots.map((w, idx) => {
                  const remedy = w.bai_on_khac_phuc;
                  return (
                    <li key={`${w.ky_nang}-${w.nhom_kien_thuc_id || idx}`} className="sd-weak-card">
                      <div className="sd-weak-card__head">
                        <div className="sd-weak-card__topic">
                          <span className={`xc-tag xc-tag--${w.ky_nang}`}>{w.ten_ky_nang}</span>
                          <strong>{w.ten_nhom}</strong>
                        </div>
                        <span className="sd-weak-card__source">
                          {WEAK_TYPE_LABEL[w.loai] || "Cần củng cố"} · {w.mo_ta}
                        </span>
                      </div>

                      {w.phan_tich_ai && <p className="sd-weak-card__ai">{w.phan_tich_ai}</p>}

                      {remedy && (
                        <div className="sd-remedy">
                          <div className="sd-remedy__meta">
                            <small>Bài ôn khắc phục</small>
                            <b>
                              {remedy.ten_cap} · {remedy.ten_bai}
                              {remedy.ten_thua ? ` (${remedy.ten_thua})` : ""}
                            </b>
                          </div>
                          <button
                            type="button"
                            className="xc-btn xc-btn--plain xc-btn--sm"
                            disabled={busyLessonId != null}
                            onClick={() => openLessonByItem(remedy)}
                          >
                            {busyLessonId === remedy.ma_goc_id ? "Đang mở…" : "Ôn ngay"}{" "}
                            <Icon name="arrow" size={15} />
                          </button>
                        </div>
                      )}
                    </li>
                  );
                })}
              </ul>
            ) : (
              <p className="xc-muted">
                Chưa phát hiện lỗ hổng nổi bật. Tiếp tục chinh phục bài mới trong lộ trình {trinhDo?.ten || "HSK 1"} nhé.
              </p>
            )}

            {strengths.length > 0 && (
              <div className="sd-strengths">
                <p className="sd-note">Chủ điểm đã nắm vững</p>
                <div className="sd-strength-chips">
                  {strengths.map((s, idx) => (
                    <Link
                      key={idx}
                      to={`/hoc-vien/on-luyen/${skillSlug(s.ky_nang)}`}
                      className="sd-strength-chip"
                    >
                      <Icon name="check" size={14} />
                      <span>
                        {s.ten_ky_nang} · {s.ten_nhom} ({s.ty_le}%)
                      </span>
                    </Link>
                  ))}
                </div>
              </div>
            )}
          </article>
        )}

        <div className="sh-col">
          <DailyMissions />

          <article className="sd-shortcuts">
            <h2 className="sd-shortcuts__title">Lối tắt luyện nhanh</h2>

            {notebook && notebook.den_han > 0 ? (
              <button
                type="button"
                className="sd-shortcut-row"
                disabled={busyReview}
                onClick={handleQuickNotebookReview}
              >
                <span className="sd-shortcut-ico sd-shortcut-ico--coral">
                  <Icon name="book" size={18} />
                </span>
                <span className="sd-shortcut-body">
                  <b>Sổ tay đến hạn ({notebook.den_han} câu)</b>
                  <small>
                    {busyReview ? "Đang mở lượt ôn…" : `Ôn ngay ${Math.min(5, notebook.den_han)} câu · miễn phí năng lượng`}
                  </small>
                </span>
                <Icon name="arrow" size={17} className="sd-shortcut-go" />
              </button>
            ) : (
              <Link to="/hoc-vien/so-tay-cau-sai" className="sd-shortcut-row">
                <span className="sd-shortcut-ico sd-shortcut-ico--coral">
                  <Icon name="book" size={18} />
                </span>
                <span className="sd-shortcut-body">
                  <b>Sổ tay câu sai</b>
                  <small>
                    {notebook?.da_cung_co > 0
                      ? `Không có câu quá hạn · đã vững ${notebook.da_cung_co} câu`
                      : "Chưa có câu sai đến hạn hôm nay"}
                  </small>
                </span>
                <Icon name="arrow" size={17} className="sd-shortcut-go" />
              </Link>
            )}

            <Link to="/hoc-vien/thi-thu" className="sd-shortcut-row">
              <span className="sd-shortcut-ico sd-shortcut-ico--exam">
                <Icon name="timer" size={18} />
              </span>
              <span className="sd-shortcut-body">
                <b>Phòng thi thử {trinhDo?.ten || "HSK"}</b>
                <small>Thi bấm giờ chuẩn cấu trúc, tự chấm sau khi nộp</small>
              </span>
              <Icon name="arrow" size={17} className="sd-shortcut-go" />
            </Link>
          </article>
        </div>
      </div>
    </section>
  );
}
