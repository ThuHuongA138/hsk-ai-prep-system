import { Link } from "react-router-dom";

import { useRequest } from "../../../shared/api/useRequest.js";
import Icon from "../../../shared/components/Icon.jsx";
import { useAuth } from "../../auth/context/AuthContext.jsx";
import "../../exam_catalog/styles/catalog.css";
import { getPracticeOverview } from "../api/practiceApi.js";
import "../styles/practice.css";
import { PRACTICE_SKILLS, SKILL_HZ, skillApi } from "../utils/skills.js";

// Lộ trình Ôn luyện 4 kỹ năng: 4 thẻ kỹ năng + 1 thẻ mục tiêu lên cấp
export default function PracticeHomePage() {
  const { token } = useAuth();
  const { data, error, loading } = useRequest((signal) => getPracticeOverview(token, signal), [token]);

  const trinhDo = data?.trinh_do;
  const currentLevel = trinhDo?.ten || "HSK 1";

  const examMax = trinhDo?.diem_toi_da_thi || 200;
  const examPass = trinhDo?.diem_dat_thi || 120;
  const examBest = trinhDo?.diem_thi_cao_nhat != null ? Math.round(trinhDo.diem_thi_cao_nhat) : 0;
  const examPct = Math.min(100, Math.round((100 * examBest) / Math.max(1, examPass)));
  const skillUnlocked = trinhDo?.so_ky_nang_vuot_cap ?? 0;
  const skillTotal = trinhDo?.tong_ky_nang ?? 4;
  const skillUnlockPct = Math.min(100, Math.round((100 * skillUnlocked) / Math.max(1, skillTotal)));

  return (
    <section className="xc sp-home">
      <header className="xc-head">
        <span className="xc-eyebrow">Lộ trình cá nhân hóa</span>
        <h1>Lộ trình ôn luyện 4 kỹ năng</h1>
        <p>
          Trình độ chính thức: <b>{currentLevel}</b>
        </p>
      </header>

      {loading && <p className="xc-muted">Đang tải lộ trình...</p>}
      {error && <p role="alert">{error}</p>}

      {data && (
        <>
          {/* 1. BỐN THẺ KỸ NĂNG CHÍNH ĐẶT NGAY TRÊN CÙNG, RÕ RÀNG & NỔI BẬT */}
          <ul className="xc-skills">
            {PRACTICE_SKILLS.map((skill) => {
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
                            {info?.so_bai > 0 ? ` · ${info.da_xong}/${info.so_bai} bài` : ""}
                          </span>
                        )}
                      </span>
                      <p>
                        {info?.bai_tiep
                          ? `${info.bai_tiep.trang_thai === "dang_lam" ? "Đang làm" : "Tiếp tục"}: ${info.bai_tiep.ten}`
                          : info?.so_bai
                            ? "Đã hoàn thành mọi bài ở cấp đang mở"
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

          {/* 2. THẺ MỤC TIÊU TIẾP THEO: HAI CÁCH LÊN CẤP */}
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
                      <b>Cách 1 · Thi thử {currentLevel}</b>
                      <span>
                        {trinhDo.diem_thi_cao_nhat != null ? `${examBest}/${examMax}đ` : "Chưa thi"} · Cần ≥ {examPass}đ
                      </span>
                    </div>
                    <span className="sp-bar sp-bar--sm" aria-hidden="true">
                      <i style={{ width: `${examPct}%` }} />
                    </span>
                  </div>

                  <div className="sp-way">
                    <div className="sp-way__row">
                      <b>Cách 2 · Vượt cấp 4 kỹ năng</b>
                      <span>
                        Đã mở {skillUnlocked}/{skillTotal} kỹ năng
                      </span>
                    </div>
                    <span className="sp-bar sp-bar--sm" aria-hidden="true">
                      <i style={{ width: `${skillUnlockPct}%` }} />
                    </span>
                  </div>
                </div>

                <div className="sp-meta-card__foot">
                  <Link className="xc-btn xc-btn--sm" to="/hoc-vien/thi-thu">
                    Thi thử thăng cấp <Icon name="arrow" size={16} />
                  </Link>
                </div>
              </article>
            )}
          </div>
        </>
      )}
    </section>
  );
}