import { Link, useParams } from "react-router-dom";

import xiangFace from "../../../assets/images/xiang/home/xiang_face.webp";
import { useRequest } from "../../../shared/api/useRequest.js";
import Icon from "../../../shared/components/Icon.jsx";
import { useAuth } from "../../auth/context/AuthContext.jsx";
import "../../../shared/styles/catalog.css";
import { getStudyOverview } from "../api/studyApi.js";
import "../styles/study.css";

const ZERO_ICONS = { 1: "doc", 2: "music", 3: "spark", 4: "chat" };
const HSK_ICONS = ["book", "chat", "users", "timer", "bag", "compass"];

function topicIcon(lesson) {
  const txt = lesson?.ten || "";
  if (/[爸妈家人朋老哥姐弟妹男女子]/.test(txt)) return "users";
  if (/[买钱块商店吃喝茶饭菜果杯]/.test(txt)) return "bag";
  if (/[天点年月日星时早晚今明昨]/.test(txt)) return "timer";
  if (/[去来校车路北南东西院站]/.test(txt)) return "compass";
  if (/[说问叫谢请好见听读名字]/.test(txt)) return "chat";
  return HSK_ICONS[((lesson?.bai_so || 1) - 1) % HSK_ICONS.length];
}

export default function StudyLevelPage({ mode }) {
  const { capId } = useParams();
  const { token } = useAuth();
  const { data, error, loading } = useRequest((signal) => getStudyOverview(token, signal), [token]);

  if (loading && !data) {
    return (
      <section className="xc st-page">
        <Link className="st-back" to="/hoc-vien/hoc-bai">
          <Icon name="arrowLeft" size={16} /> Tất cả cấp độ
        </Link>
        <p className="xc-muted">Đang tải danh sách bài…</p>
      </section>
    );
  }

  if (error) {
    return (
      <section className="xc st-page">
        <Link className="st-back" to="/hoc-vien/hoc-bai">
          <Icon name="arrowLeft" size={16} /> Tất cả cấp độ
        </Link>
        <p role="alert">{error}</p>
      </section>
    );
  }

  if (!data) {
    return (
      <section className="xc st-page">
        <Link className="st-back" to="/hoc-vien/hoc-bai">
          <Icon name="arrowLeft" size={16} /> Tất cả cấp độ
        </Link>
        <div className="xc-empty">
          <p>Chưa có dữ liệu cấp độ này.</p>
        </div>
      </section>
    );
  }

  if (mode === "nhap_mon") {
    const zero = data.nhap_mon;
    return (
      <section className="xc st-page">
        <div className="st-top-bar">
          <Link className="st-back" to="/hoc-vien/hoc-bai">
            <Icon name="arrowLeft" size={16} /> Tất cả cấp độ
          </Link>
          <span className="st-pill">
            <Icon name="sprout" size={14} /> Miễn năng lượng
          </span>
        </div>

        <div className="st-panel">
          <div className="st-panel__head">
            <div>
              <h1>Bắt đầu từ số 0</h1>
              <p className="st-panel__desc">
                {zero.da_hoc}/{zero.tong_bai} bài ({zero.phan_tram}%)
              </p>
            </div>
          </div>
          <progress className="st-bar st-bar--lg" max={100} value={zero.phan_tram} aria-label={`Tiến độ ${zero.phan_tram}%`} />

          <ul className="st-lesson-grid">
            {zero.danh_sach_bai.map((b) => (
              <li key={b.bai_so}>
                <Link
                  className={`st-lesson-card${b.da_hoc ? " is-done" : ""}`}
                  to={`/hoc-vien/hoc-bai/nhap-mon/${b.bai_so}`}
                >
                  <span className="st-lesson-card__top">
                    <span className="st-card-ico" aria-hidden="true">
                      <Icon name={ZERO_ICONS[b.bai_so] || "doc"} size={20} />
                    </span>
                    <span className="st-lesson-card__num">Bài {b.bai_so}</span>
                    <span className={`st-pill${b.da_hoc ? " st-pill--done" : ""}`}>
                      {b.da_hoc && <Icon name="check" size={12} />}
                      {b.da_hoc ? "Đã hoàn thành" : "Chưa học"}
                    </span>
                    {b.da_hoc && (
                      <img className="st-lesson-card__stamp" src={xiangFace} alt="" aria-hidden="true" />
                    )}
                  </span>
                  <span className="st-lesson-card__title">{b.ten}</span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </section>
    );
  }

  const level = (data.cap_do || []).find((c) => String(c.id) === String(capId));
  if (!level) {
    return (
      <section className="xc st-page">
        <Link className="st-back" to="/hoc-vien/hoc-bai">
          <Icon name="arrowLeft" size={16} /> Tất cả cấp độ
        </Link>
        <div className="xc-empty">
          <p>Không tìm thấy cấp độ HSK này.</p>
        </div>
      </section>
    );
  }

  const nextLevel = (data.cap_do || []).find((c) => c.thu_tu === level.thu_tu + 1) || null;
  const remaining = Math.max(0, level.tong_bai - level.da_hoc);

  return (
    <section className="xc st-page">
      <div className="st-top-bar">
        <Link className="st-back" to="/hoc-vien/hoc-bai">
          <Icon name="arrowLeft" size={16} /> Tất cả cấp độ
        </Link>
        {level.mo ? (
          <span className="st-pill">
            <Icon name="sprout" size={14} />
            {level.mien_nang_luong ? "Miễn năng lượng" : "+1 năng lượng khi học xong bài mới"}
          </span>
        ) : (
          <span className="st-pill st-pill--lock">
            <Icon name="lock" size={14} /> Đang khóa
          </span>
        )}
      </div>

      <div className="st-panel">
        <div className="st-panel__head">
          <div>
            <h1>{level.ten}</h1>
            <p className="st-panel__desc">
              {level.mo
                ? `${level.da_hoc}/${level.tong_bai} bài (${level.phan_tram}%)` +
                  (nextLevel && remaining > 0 ? ` · Còn ${remaining} bài nữa mở ${nextLevel.ten}` : "")
                : "Hoàn thành 100% bài học cấp trước, đỗ Thi thử hoặc vượt cấp 4/4 kỹ năng để mở khóa cấp này."}
            </p>
          </div>
        </div>

        {level.mo && (
          <progress
            className="st-bar st-bar--lg"
            max={100}
            value={level.phan_tram}
            aria-label={`Tiến độ ${level.ten} ${level.phan_tram}%`}
          />
        )}

        {!level.mo ? (
          <div className="xc-empty">
            <p>{level.ten} chưa mở khóa.</p>
          </div>
        ) : !level.danh_sach_bai.length ? (
          <div className="xc-empty">
            <p>Chưa có từ vựng xuất bản cho {level.ten}.</p>
          </div>
        ) : (
          <ul className="st-lesson-grid">
            {level.danh_sach_bai.map((b) => (
              <li key={b.bai_so}>
                <Link
                  className={`st-lesson-card${b.da_hoc ? " is-done" : ""}`}
                  to={`/hoc-vien/hoc-bai/cap/${level.id}/${b.bai_so}`}
                >
                  <span className="st-lesson-card__top">
                    <span className="st-card-ico" aria-hidden="true">
                      <Icon name={topicIcon(b)} size={20} />
                    </span>
                    <span className="st-lesson-card__num">Bài {b.bai_so}</span>
                    <span className={`st-pill${b.da_hoc ? " st-pill--done" : ""}`}>
                      {b.da_hoc && <Icon name="check" size={12} />}
                      {b.da_hoc ? "Đã hoàn thành" : "Chưa học"}
                    </span>
                    {b.da_hoc && (
                      <img className="st-lesson-card__stamp" src={xiangFace} alt="" aria-hidden="true" />
                    )}
                  </span>
                  <span className="st-lesson-card__title">{b.ten}</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
