import { Link } from "react-router-dom";

import { useRequest } from "../../../shared/api/useRequest.js";
import Icon from "../../../shared/components/Icon.jsx";
import { useAuth } from "../../auth/context/AuthContext.jsx";
import "../../../shared/styles/catalog.css";
import { getStudyOverview } from "../api/studyApi.js";
import "../styles/study.css";

export default function StudyHomePage() {
  const { token } = useAuth();
  const { data, error, loading } = useRequest((signal) => getStudyOverview(token, signal), [token]);

  if (loading && !data) {
    return (
      <section className="xc st-page">
        <p className="xc-muted">Đang tải danh sách cấp độ…</p>
      </section>
    );
  }

  if (error) {
    return (
      <section className="xc st-page">
        <p role="alert">{error}</p>
      </section>
    );
  }

  if (!data) {
    return (
      <section className="xc st-page">
        <div className="xc-empty">
          <p>Chưa có dữ liệu bài học.</p>
        </div>
      </section>
    );
  }

  const zero = data.nhap_mon;
  const levels = data.cap_do || [];

  return (
    <section className="xc st-page">
      <header className="st-simple-head">
        <h1>Học bài</h1>
      </header>

      <div className="st-five-grid" role="list" aria-label="Chọn cấp độ học">
        <Link
          className={`st-lv-card${zero.phan_tram === 100 ? " is-done" : ""}`}
          to="/hoc-vien/hoc-bai/nhap-mon"
          role="listitem"
        >
          <span className="st-lv-card__top">
            <span className="st-card-ico" aria-hidden="true">
              <Icon name={zero.phan_tram === 100 ? "check" : "sprout"} size={22} />
            </span>
            <span className={`st-pill${zero.phan_tram === 100 ? " st-pill--done" : ""}`}>
              {zero.phan_tram === 100 ? "Hoàn thành" : "Miễn năng lượng"}
            </span>
          </span>
          <strong className="st-lv-card__title">Bắt đầu từ số 0</strong>
          <span className="st-lv-card__meta">
            {zero.da_hoc}/{zero.tong_bai} bài · {zero.phan_tram}%
          </span>
          <progress className="st-bar" max={100} value={zero.phan_tram} aria-label={`Tiến độ Bắt đầu từ số 0 ${zero.phan_tram}%`} />
        </Link>

        {levels.map((lv) => (
          <Link
            key={lv.id}
            className={`st-lv-card${!lv.mo ? " is-locked" : lv.phan_tram === 100 ? " is-done" : ""}`}
            to={`/hoc-vien/hoc-bai/cap/${lv.id}`}
            role="listitem"
          >
            <span className="st-lv-card__top">
              <span className="st-card-ico" aria-hidden="true">
                <Icon name={!lv.mo ? "lock" : lv.phan_tram === 100 ? "check" : "layers"} size={22} />
              </span>
              {lv.mo ? (
                <span className={`st-pill${lv.phan_tram === 100 ? " st-pill--done" : ""}`}>
                  {lv.phan_tram === 100 ? "Hoàn thành" : lv.mien_nang_luong ? "Miễn năng lượng" : "Đang mở"}
                </span>
              ) : (
                <span className="st-pill st-pill--lock">Đang khóa</span>
              )}
            </span>
            <strong className="st-lv-card__title">{lv.ten}</strong>
            <span className="st-lv-card__meta">
              {lv.mo ? `${lv.da_hoc}/${lv.tong_bai} bài · ${lv.phan_tram}%` : "Hoàn thành cấp trước để mở"}
            </span>
            <progress
              className="st-bar"
              max={100}
              value={lv.mo ? lv.phan_tram : 0}
              aria-label={`Tiến độ ${lv.ten}`}
            />
          </Link>
        ))}
      </div>
    </section>
  );
}
