import { useEffect, useState } from "react";

import { useAuth } from "../../auth/context/AuthContext.jsx";
import { listMyReports } from "../api/reportsApi.js";
import "../styles/reports.css";

const RESULT = {
  da_sua: "Đã sửa câu hỏi",
  khong_phai_loi: "Không phải lỗi",
  giu_nguyen: "Phúc khảo: giữ nguyên điểm",
  sua_diem: "Phúc khảo: đã sửa điểm",
};

function status(r) {
  if (r.xu_ly_luc) return RESULT[r.ket_luan] || "Đã xử lý";
  return r.nhan_luc ? "Giảng viên đang xử lý" : "Chờ tiếp nhận";
}

// Danh sách báo lỗi học viên đã gửi kèm kết luận và phản hồi của Giảng viên (trang Cá nhân)
export default function MyReports() {
  const { token } = useAuth();
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");
  const [tick, setTick] = useState(0);

  useEffect(() => {
    const c = new AbortController();
    setError("");
    listMyReports(token, c.signal)
      .then((d) => !c.signal.aborted && setItems(d.muc || []))
      .catch((err) => {
        if (!c.signal.aborted && err?.name !== "AbortError") {
          setError(err?.message || "Không tải được danh sách báo lỗi đã gửi");
        }
      });
    return () => c.abort();
  }, [token, tick]);

  if (error) {
    return (
      <div className="pf-card rq-mine">
        <h2>Báo lỗi và phúc khảo đã gửi</h2>
        <p role="alert">{error}</p>
        <button type="button" className="xc-btn xc-btn--plain xc-btn--sm" onClick={() => setTick((k) => k + 1)}>
          Thử tải lại
        </button>
      </div>
    );
  }
  if (!items || items.length === 0) return null;
  return (
    <div className="pf-card rq-mine">
      <h2>Báo lỗi và phúc khảo đã gửi</h2>
      <ul>
        {items.map((r) => (
          <li key={r.id}>
            <div className="rq-mine__top">
              <span className="hz">{r.noi_dung_cau || "Câu hỏi"}</span>
              <span className={`rq-tag${r.xu_ly_luc ? " is-done" : ""}`}>{status(r)}</span>
            </div>
            <small>{r.loai === "cham_sai" ? `[Xin phúc khảo điểm bài Viết] ${r.ly_do}` : r.ly_do}</small>
            {r.phan_hoi && <p className="rq-reply"><b>Giảng viên phản hồi:</b> {r.phan_hoi}</p>}
          </li>
        ))}
      </ul>
    </div>
  );
}
