import { useEffect, useState } from "react";
import { Navigate, useLocation } from "react-router-dom";

import { useAuth } from "../features/auth/context/AuthContext.jsx";
import { getPlacementGate } from "../features/placement/api/placementApi.js";
import { getPracticeOverview } from "../features/practice/api/practiceApi.js";
import StudentStats from "../features/practice/components/StudentStats.jsx";
import DictionaryButton from "../features/search/components/DictionaryButton.jsx";
import { useTheme } from "../shared/hooks/useTheme.js";
import { STUDENT_MENU } from "../shared/navigation/roleMenus.js";
import StaffLayout from "./StaffLayout.jsx";
import "./studentShell.css";

export default function StudentLayout() {
  const { token } = useAuth();
  const location = useLocation();
  const [theme] = useTheme();
  const [stats, setStats] = useState(null);
  const [gate, setGate] = useState(null);
  const [gateErr, setGateErr] = useState("");
  const [tick, setTick] = useState(0);

  // Đặt lại ngay thống kê & cổng kiểm tra khi đổi tài khoản (tránh hiển thị tạm dữ liệu người trước - AT29)
  useEffect(() => {
    setStats(null);
    setGate(null);
    setGateErr("");
  }, [token]);

  // Nhận năng lượng/KN ở trang con -> tải lại số trên thanh trên
  useEffect(() => {
    const refresh = () => setTick((t) => t + 1);
    window.addEventListener("xianglingo:stats", refresh);
    return () => window.removeEventListener("xianglingo:stats", refresh);
  }, []);

  // Kiểm tra cổng Đánh giá đầu vào 11 câu (chặn nháy màn hình học viên trước khi biết trạng thái cổng)
  useEffect(() => {
    if (!token) return undefined;
    let active = true;
    const controller = new AbortController();
    setGateErr("");
    getPlacementGate(token, controller.signal)
      .then((res) => {
        if (active) setGate(res);
      })
      .catch((err) => {
        if (active && err?.name !== "AbortError") {
          setGateErr(err?.message || "Không kiểm tra được trạng thái lộ trình học tập");
        }
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [token, tick]);

  // Lấy Trình độ HSK, Năng lượng, KN trên thanh trên (chỉ sau khi cổng đầu vào hợp lệ)
  useEffect(() => {
    if (!token || !gate || gate.tu_dong_chuyen_huong) return undefined;
    const controller = new AbortController();
    getPracticeOverview(token, controller.signal).then(setStats).catch(() => {});
    return () => controller.abort();
  }, [token, gate, location.pathname, tick]);

  if (gateErr && !gate) {
    return (
      <div className="xg xc sl-gate-wrap" data-theme={theme}>
        <div className="sl-gate-card" role="alert">
          <p>{gateErr}</p>
          <button type="button" className="xc-btn" onClick={() => setTick((t) => t + 1)}>
            Thử lại
          </button>
        </div>
      </div>
    );
  }

  if (!gate) {
    return (
      <div className="xg xc sl-gate-wrap" data-theme={theme} aria-busy="true">
        <p className="xc-muted">Đang mở không gian học tập…</p>
      </div>
    );
  }

  // Chưa hoàn tất bài Đánh giá đầu vào 11 câu & AI phân tích -> đưa thẳng tới bước đánh giá trước khi vào học
  if (gate.tu_dong_chuyen_huong) {
    return <Navigate to={gate.tu_dong_chuyen_huong} replace />;
  }

  return (
    <StaffLayout
      roleLabel="Học viên"
      menu={STUDENT_MENU}
      tabs
      variant="student"
      topExtra={
        <>
          <DictionaryButton />
          <StudentStats stats={stats} />
        </>
      }
    />
  );
}
