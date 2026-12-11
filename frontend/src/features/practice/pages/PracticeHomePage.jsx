import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useRequest } from "../../../shared/api/useRequest.js";
import Icon from "../../../shared/components/Icon.jsx";
import { useAuth } from "../../auth/context/AuthContext.jsx";
import "../../../shared/styles/catalog.css";
import { getPersonalDashboard, getPracticeOverview, startLesson } from "../api/practiceApi.js";
import "../styles/practice.css";
import { PRACTICE_SKILLS, SKILL_HZ, skillApi } from "../utils/skills.js";

export default function PracticeHomePage() {
  const { token } = useAuth();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const { data, error, loading } = useRequest((signal) => getPracticeOverview(token, signal), [token]);

  const trinhDo = data?.trinh_do;
  const currentLevel = trinhDo?.ten || "HSK 1";
  const skills = PRACTICE_SKILLS.filter((skill) => (skill.minLevel ?? 1) <= (trinhDo?.thu_tu ?? 1));
  const nextLessons = (data?.ky_nang ?? [])
    .filter((skill) => skill.cap_do?.ten === currentLevel && skill.bai_tiep)
    .map((skill) => skill.bai_tiep);
  const review = data?.tien_do_on_luyen;
  const reviewLeft = review ? Math.max(0, review.tong_bai - review.da_dat - review.da_vuot) : 0;
  const reviewDone = Boolean(review?.tong_bai && reviewLeft === 0);

  async function continuePractice() {
    setBusy(true);
    setNotice("");
    try {
      let lesson = nextLessons.find((item) => item.trang_thai === "dang_lam");
      if (!lesson) {
        const dashboard = await getPersonalDashboard(token);
        const suggested = dashboard.bai_hom_nay;
        lesson = suggested && suggested.cap_do_id === trinhDo?.id && !["da_xong", "da_vuot"].includes(suggested.trang_thai)
          ? suggested
          : nextLessons[0];
      }
      if (!lesson) {
        setNotice("Chưa có bài Ôn luyện để tiếp tục.");
        return;
      }
      const attemptId = lesson.luot_dang_lam ?? (await startLesson(token, lesson.ma_goc_id)).luot_id;
      navigate(`/on-luyen/bai/${attemptId}`);
    } catch (err) {
      setNotice(err?.message || "Chưa mở được bài Ôn luyện.");
    } finally {
      setBusy(false);
    }
  }

  const steps = review ? [
    {
      title: `Ôn luyện ${currentLevel}`,
      detail: review.tong_bai ? `Đã hoàn thành ${review.tong_bai - reviewLeft}/${review.tong_bai} bài · Đã vượt ${review.da_vuot} bài` : "Chưa có bài ôn đã xuất bản.",
      locked: !review.tong_bai,
      done: reviewDone,
      action: review.tong_bai > 0 && !reviewDone && { label: "Tiếp tục ôn luyện", onClick: continuePractice },
    },
    {
      title: `Thi thử ${currentLevel}`,
      detail: reviewDone ? "Bạn đã đủ tiến độ Ôn luyện để vào phòng chờ Thi thử."
        : review.tong_bai ? `Còn ${reviewLeft} bài cần hoàn thành.` : `Mở sau khi hoàn thành bài Ôn luyện ${currentLevel}.`,
      locked: !reviewDone,
      readyLabel: "Đủ tiến độ",
      action: reviewDone && { label: "Vào phòng chờ", to: "/hoc-vien/thi-thu" },
    },
  ] : [];

  const examMax = trinhDo?.diem_toi_da_thi || 200;
  const examPass = trinhDo?.diem_dat_thi || 120;
  const examBest = trinhDo?.diem_thi_cao_nhat != null ? Math.round(trinhDo.diem_thi_cao_nhat) : 0;
  const examPct = Math.min(100, Math.round((100 * examBest) / Math.max(1, examPass)));

  return (
    <section className="xc sp-home">
      <header className="xc-head">
        <h1>Ôn luyện</h1>
        <p>
          Trình độ hiện tại <b>{currentLevel}</b>
        </p>
      </header>

      {loading && <p className="xc-muted">Đang tải lộ trình...</p>}
      {error && <p role="alert">{error}</p>}
      {!loading && !error && !data && <p className="xc-muted">Chưa có dữ liệu Ôn luyện.</p>}

      {data && (
        <>
          {steps.length > 0 && (
            <article className="sp-course">
              <h2>Tiến độ luyện thi {currentLevel}</h2>
              <ol className="sp-course__steps">
                {steps.map(({ title, detail, done, locked, action, readyLabel }) => (
                  <li key={title} className={`sp-course__step${action ? " is-current" : ""}`}>
                    <div className="sp-course__body">
                      <h3><Icon name={locked ? "lock" : done ? "check" : "book"} size={16} />{title}</h3>
                      <p>{detail}</p>
                    </div>
                    <span className={`sp-pill${locked ? "" : " sp-pill--teal"}`}>
                      {locked ? "Đang khóa" : done ? "Hoàn thành" : readyLabel || "Đang học"}
                    </span>
                    {action && (action.to
                      ? <Link className="xc-btn xc-btn--sm" to={action.to}>{action.label}</Link>
                      : <button type="button" className="xc-btn xc-btn--sm" onClick={action.onClick} disabled={busy}>
                        {busy ? "Đang mở bài..." : action.label} <Icon name="arrow" size={16} />
                      </button>)}
                  </li>
                ))}
              </ol>
              {notice && <p role="alert">{notice}</p>}
            </article>
          )}
          <h2 id="ky-nang-on-luyen-title">Ôn luyện theo kỹ năng</h2>
          <ul id="ky-nang-on-luyen" className="xc-skills" aria-labelledby="ky-nang-on-luyen-title">
            {skills.map((skill) => {
              const info = data.ky_nang?.find((s) => s.ky_nang === skillApi(skill.slug));
              const pct = info?.so_bai ? Math.round((100 * info.da_xong) / info.so_bai) : 0;
              return (
                <li key={skill.slug}>
                  <Link className={`xc-skill sk-${skill.slug}`} to={`/hoc-vien/on-luyen/${skill.slug}`}>
                    <span className="xc-tile xc-tile--lg" aria-hidden="true">
                      {SKILL_HZ[skill.slug]}
                    </span>
                    <span className="xc-skill__body sp-skill">
                      <span className="sp-skill__head">
                        <h2>{skill.label}</h2>
                        {info?.cap_do?.ten && (
                          <span className="sp-skill__badge">
                            {info.cap_do.ten}
                            {info.so_bai > 0 ? ` · Đã đạt ${info.da_xong}/${info.so_bai} bài` : ""}
                            {info.da_vuot > 0 ? ` · Đã vượt ${info.da_vuot} bài` : ""}
                          </span>
                        )}
                      </span>
                      <p>
                        {info?.bai_tiep
                          ? `${info.bai_tiep.trang_thai === "dang_lam" ? "Đang làm" : "Tiếp tục"}: ${info.bai_tiep.ten}`
                          : info?.so_bai
                            ? info.da_xong === info.so_bai ? "Đã đạt tất cả bài ở cấp đang mở" : "Mở bản đồ để xem các bài còn lại"
                            : "Chưa có bài đã xuất bản"}
                      </p>
                      {info?.so_bai > 0 ? (
                        <span
                          className="sp-bar"
                          role="progressbar"
                          aria-valuemin={0}
                          aria-valuemax={info.so_bai}
                          aria-valuenow={info.da_xong}
                          aria-label={`Tiến độ ${skill.label}`}
                        >
                          <i style={{ width: `${pct}%` }} />
                        </span>
                      ) : (
                        <small>Giảng viên chưa xuất bản bài cho phần này.</small>
                      )}
                    </span>
                    <span className="sp-skill__go" aria-hidden="true">
                      <Icon name="arrow" size={18} />
                    </span>
                  </Link>
                </li>
              );
            })}
          </ul>

          <div className="sp-meta-grid is-single">
            {trinhDo?.cap_tiep_theo && (
              <article className="sp-meta-card">
                <div className="sp-meta-card__top">
                  <div>
                    <span className="xc-eyebrow">Mục tiêu tiếp theo</span>
                    <h2>
                      Nâng từ {currentLevel} lên {trinhDo.cap_tiep_theo}
                    </h2>
                  </div>
                  {trinhDo.tran_nang_luong_tiep && (
                    <span className="sp-pill sp-pill--teal">
                      Mở bình {trinhDo.tran_nang_luong_tiep}/{trinhDo.tran_nang_luong_tiep}
                    </span>
                  )}
                </div>

                <div className="sp-ways">
                  <div className="sp-way">
                    <div className="sp-way__row">
                      <b>Hoàn thành 100% Ôn luyện {currentLevel} → Thi thử {currentLevel}</b>
                      <span>
                        {trinhDo.diem_thi_cao_nhat != null ? `${examBest}/${examMax}đ` : "Chưa thi"} · Cần ≥ {examPass}đ
                      </span>
                    </div>
                    <span className="sp-bar sp-bar--sm" aria-hidden="true">
                      <i style={{ width: `${examPct}%` }} />
                    </span>
                  </div>
                </div>

                {reviewDone && (
                  <div className="sp-meta-card__foot">
                    <Link className="xc-btn xc-btn--sm" to="/hoc-vien/thi-thu">
                      Thi thử thăng cấp <Icon name="arrow" size={16} />
                    </Link>
                  </div>
                )}
              </article>
            )}
          </div>
        </>
      )}
    </section>
  );
}
