/**
 * Phòng chờ Thi thử HSK trên máy tính (`/hoc-vien/thi-thu` — chuẩn HSK iBT / 汉考国际机考考前须知).
 * - Không hiển thị HSK 1–4 để tự chọn và không tiết lộ tên cấp độ trước giờ thi.
 * - Đầy đủ bước Kiểm tra thiết bị âm thanh (试音), 6 quy chế phòng thi chuẩn HSK thật,
 *   và ô tích cam kết bắt buộc trước khi mở khóa nút "Bắt đầu thi thử".
 */
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useRequest } from "../../../shared/api/useRequest.js";
import Icon from "../../../shared/components/Icon.jsx";
import { useAuth } from "../../auth/context/AuthContext.jsx";
import "../../../shared/styles/catalog.css";
import { getExamLobby, startRandomExam, startReadiness } from "../api/mockTestApi.js";
import "../styles/mockTest.css";

const SKILL_VI = { nghe: "Nghe hiểu (听力)", doc: "Đọc hiểu (阅读)", viet: "Viết (书写)" };

function playSpeakerTestTone() {
  const AudioCtx = window.AudioContext || window.webkitAudioContext;
  if (!AudioCtx) return false;
  const ctx = new AudioCtx();
  const notes = [523.25, 659.25, 783.99];
  notes.forEach((freq, idx) => {
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "sine";
    osc.frequency.value = freq;
    const startAt = ctx.currentTime + idx * 0.18;
    gain.gain.setValueAtTime(0.001, startAt);
    gain.gain.exponentialRampToValueAtTime(0.18, startAt + 0.03);
    gain.gain.exponentialRampToValueAtTime(0.001, startAt + 0.22);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(startAt);
    osc.stop(startAt + 0.24);
  });
  setTimeout(() => ctx.close().catch(() => {}), 900);
  return true;
}

export default function MockTestLobbyPage() {
  const { user, token } = useAuth();
  const navigate = useNavigate();
  const { data, error, loading } = useRequest((signal) => getExamLobby(token, signal), [token]);
  const [starting, setStarting] = useState(false);
  const [audioChecked, setAudioChecked] = useState(false);
  const [agreedRules, setAgreedRules] = useState(false);
  const [testingSound, setTestingSound] = useState(false);
  const [notice, setNotice] = useState("");
  const soundTimerRef = useRef(null);

  useEffect(() => () => {
    if (soundTimerRef.current) clearTimeout(soundTimerRef.current);
  }, []);

  function handleAudioTest() {
    if (testingSound) return;
    setTestingSound(true);
    try {
      playSpeakerTestTone();
      if (soundTimerRef.current) clearTimeout(soundTimerRef.current);
      soundTimerRef.current = setTimeout(() => {
        setAudioChecked(true);
        setTestingSound(false);
      }, 650);
    } catch {
      setAudioChecked(true);
      setTestingSound(false);
    }
  }

  async function handleStart(preparation = false) {
    if (starting || (!preparation && !data?.san_sang_thi)) return;
    if (data?.luot_dang_lam) {
      navigate(`/thi-thu/lam-bai/${data.luot_dang_lam.luot_id}`);
      return;
    }
    if (!preparation && !agreedRules) return;
    setStarting(true);
    setNotice("");
    try {
      const res = await (preparation ? startReadiness(token) : startRandomExam(token));
      navigate(`/thi-thu/lam-bai/${res.luot_id}`);
    } catch (err) {
      setNotice(err?.message || "Chưa mở được bài. Vui lòng thử lại.");
      setStarting(false);
    }
  }

  const activeExam = data?.luot_dang_lam;
  const prep = data?.on_tong_hop;
  const skillsText = (data?.ky_nang ?? ["nghe", "doc"]).map((k) => SKILL_VI[k] || k).join(" → ");

  return (
    <section className="xc ibt-lobby-page">
      <div className="ibt-lobby">
        <header className="ibt-lobby__banner">
          <div className="ibt-lobby__kicker">
            <span className="ibt-seal-badge">汉语水平考试 · 网络机考系统</span>
            <Link className="ibt-hist-link" to="/hoc-vien/lich-su-thi">
              <Icon name="doc" size={16} /> Lịch sử thi thử
            </Link>
          </div>
          <h1>Phòng thi thử HSK trực tuyến</h1>
          <p>
            Hệ thống cấp đề ngẫu nhiên theo trình độ hiện tại. Bài thi có băng nghe, đồng hồ đếm ngược và khóa phần đã nộp.
          </p>
        </header>

        {loading && <p className="xc-muted">Đang kiểm tra trạng thái phòng thi…</p>}
        {error && <p role="alert">{error}</p>}
        {data?.ly_do_khoa && (
          <div className="ibt-upgrade-note" role="status">
            <strong>Thi thử đang khóa</strong>
            <span>{data.ly_do_khoa}</span>
            <Link to="/hoc-vien/on-luyen">Tiếp tục ôn luyện</Link>
          </div>
        )}

        {data && (
          <div className="ibt-lobby__grid">
            {/* Cột trái: Thông tin ca thi & Kiểm tra âm thanh (试音) */}
            <div className="ibt-pass-card">
              <div className="ibt-pass-card__head">
                <Icon name="user" size={18} />
                <h2>Thông tin thí sinh & Ca thi</h2>
              </div>

              <dl className="ibt-meta-list">
                <div>
                  <dt>Họ tên thí sinh</dt>
                  <dd>{user?.ho_ten || "Học viên"}</dd>
                </div>
                <div>
                  <dt>Cơ chế phát đề</dt>
                  <dd>Ngẫu nhiên bảo mật theo trình độ hiện tại</dd>
                </div>
                <div>
                  <dt>Cấu trúc bài thi</dt>
                  <dd>
                    {data.so_cau_chuan} câu tính điểm · {data.thoi_luong_phut} phút
                  </dd>
                </div>
                <div>
                  <dt>Trình tự phần thi</dt>
                  <dd>{skillsText}</dd>
                </div>
              {!activeExam && data.phut_tung_phan && (
                <div>
                  <dt>Thời gian tham khảo từng phần</dt>
                  <dd>{Object.entries(data.phut_tung_phan).map(([skill, minutes]) =>
                    `${SKILL_VI[skill] || skill} ${minutes} phút`).join(" · ")}</dd>
                </div>
              )}
                <div>
                  <dt>Điểm chuẩn xét Đạt</dt>
                  <dd>
                    Từ {data.diem_dat_thi} trên {data.diem_toi_da_thi} điểm trở lên
                  </dd>
                </div>
                <div>
                  <dt>Phím tắt làm bài</dt>
                  <dd>← / → chuyển câu · A–F (1–6) chọn · M gắn cờ</dd>
                </div>
              </dl>

              {data.san_sang_thi && data.ten_cap_tiep_theo ? (
                <div className="ibt-upgrade-note">
                  <strong>
                    Quy định nâng trình độ từ {data.ten_trinh_do_hien_tai} lên {data.ten_cap_tiep_theo}
                  </strong>
                  <span>
                    Đạt từ{" "}
                    <b>
                      {data.diem_dat_thi}/{data.diem_toi_da_thi} điểm
                    </b>{" "}
                    sẽ tự động nâng tài khoản lên <b>{data.ten_cap_tiep_theo}</b> và mở khóa toàn bộ lộ trình mới.
                  </span>
                </div>
              ) : null}

              <div className={`ibt-audio-check${audioChecked ? " is-ok" : ""}`}>
                <div>
                  <strong>
                    <Icon name="audio" size={17} /> Bước 1: Kiểm tra loa / tai nghe (试音)
                  </strong>
                  <p>
                    Trong phòng thi thật, băng Nghe phát tự động không cho phép kéo tua lại. Hãy kiểm tra loa hoặc tai nghe ngay trước khi bắt đầu.
                  </p>
                </div>
                <button
                  type="button"
                  className="xc-btn xc-btn--plain xc-btn--sm"
                  onClick={handleAudioTest}
                  disabled={testingSound}
                >
                  {testingSound
                    ? "Đang phát âm báo…"
                    : audioChecked
                      ? "✓ Thiết bị âm thanh hoạt động tốt (Thử lại)"
                      : "Phát âm thanh kiểm tra loa"}
                </button>
              </div>
            </div>

            {/* Cột phải: 6 Quy chế chuẩn HSK máy tính thật & Cam kết bắt đầu */}
            <div className="ibt-rules-card">
              {activeExam ? (
                <div className="ibt-resume-alert">
                  <strong>{activeExam.on_tong_hop ? "Đang làm bài Ôn tổng hợp" : "Đang có ca thi chưa nộp bài"}</strong>
                  {activeExam.cho_gui_lai ? <p>Đã hết giờ. Hãy quay lại để gửi bản đã lưu trên thiết bị này.</p> : <p>
                    Đồng hồ máy chủ vẫn đang chạy (còn khoảng{" "}
                    <b>{Math.max(1, Math.ceil(activeExam.con_lai_giay / 60))} phút</b>). Bấm nút bên dưới để quay lại đúng câu và phần thi đang làm dở.
                  </p>}
                </div>
              ) : null}

              <h2>Quy chế phòng thi HSK trên máy tính</h2>
              <ul className="xc-checks">
                <li>
                  <Icon name="check" />
                  <span>
                    <b>Khóa phần thi một chiều (严禁跨区):</b> Làm lần lượt theo đúng thứ tự <b>{skillsText}</b>. Khi đang thi Nghe không được mở trước phần sau; đã chốt chuyển sang phần kế tiếp sẽ <b>khóa vĩnh viễn phần trước</b> (không thể quay lại sửa).
                  </span>
                </li>
                <li>
                  <Icon name="check" />
                  <span>
                    <b>Quy định âm thanh phần Nghe:</b> Băng nghe phát tốc độ chuẩn 1.0x, <b>không hỗ trợ tạm dừng hay kéo thanh tua lại</b> giống hệt phòng thi HSK quốc tế.
                  </span>
                </li>
                <li>
                  <Icon name="check" />
                  <span>
                    <b>Đồng hồ máy chủ chạy liên tục & Tự động lưu:</b> Đáp án lưu ngay khi chọn. Nếu bấm <code>F5</code> hoặc thoát trang vào lại, đồng hồ vẫn tiếp tục đếm ngược và giữ nguyên đúng bộ đề đang thi.
                  </span>
                </li>
                <li>
                  <Icon name="check" />
                  <span>
                    <b>Điều hướng trong phần đang mở:</b> Trong nội bộ một phần kỹ năng, thí sinh tự do chuyển câu bằng Phiếu trả lời điện tử, phím mũi tên <code>← / →</code>, chọn nhanh bằng <code>1–6 / A–F</code> và gắn cờ xem lại bằng phím <code>M</code>.
                  </span>
                </li>
                <li>
                  <Icon name="check" />
                  <span>
                    <b>Thu bài tự động:</b> Hết giờ từng kỹ năng, hệ thống khóa phần vừa làm và mở phần kế tiếp. Hết giờ phần cuối, hệ thống nộp bài.
                  </span>
                </li>
              </ul>

              {notice && <p role="alert">{notice}</p>}

              <div className="ibt-start-box">
                {!activeExam && prep?.co_de && !prep.dat && (
                  <>
                    <h3>Ôn tổng hợp {data.ten_trinh_do_hien_tai} (tùy chọn)</h3>
                    <p>
                      Đạt {prep.diem_dat_tung_ky_nang}/100 ở từng kỹ năng.
                      {" "}{Object.entries(prep.phut_tung_phan).map(([skill, minutes]) => (
                        (SKILL_VI[skill] || skill) + " " + minutes + " phút"
                      )).join(" · ")}
                    </p>
                    {prep.luot_gan_nhat && (
                      <Link to={"/thi-thu/ket-qua/" + prep.luot_gan_nhat}>Xem kết quả Ôn tổng hợp gần nhất</Link>
                    )}
                    {prep.cho_cham ? (
                      <p role="status">Bài gần nhất đang chờ chấm Viết.</p>
                    ) : (
                      <button type="button" className="xc-btn xc-btn--block xc-btn--exam" disabled={starting}
                        onClick={() => handleStart(true)}>
                        {starting ? "Đang mở bài…" : prep.luot_gan_nhat ? "Làm lại Ôn tổng hợp" : "Bắt đầu Ôn tổng hợp"}
                      </button>
                    )}
                  </>
                )}
                {!activeExam && data.san_sang_thi && (
                  <label className="ibt-agree-row">
                    <input
                      type="checkbox"
                      checked={agreedRules}
                      onChange={(e) => setAgreedRules(e.target.checked)}
                    />
                    <span>
                      Tôi đã kiểm tra âm thanh và xác nhận tuân thủ nghiêm túc các quy chế phòng thi HSK trên.
                    </span>
                  </label>
                )}

                <button
                  type="button"
                  className={`xc-btn xc-btn--block ${activeExam ? "xc-btn--coral" : "xc-btn--exam"}`}
                  disabled={starting || !data.san_sang_thi || (!activeExam && !agreedRules)}
                  onClick={() => handleStart()}
                >
                  {starting
                    ? "Đang mở niêm phong đề thi…"
                    : activeExam
                      ? activeExam.cho_gui_lai ? "Quay lại để gửi bài đã lưu" : activeExam.on_tong_hop ? "Tiếp tục Ôn tổng hợp" : "Quay lại phòng thi đang làm"
                      : data.san_sang_thi
                        ? "Bắt đầu thi thử"
                        : "Thi thử đang khóa"}{" "}
                  <Icon name="arrow" />
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
