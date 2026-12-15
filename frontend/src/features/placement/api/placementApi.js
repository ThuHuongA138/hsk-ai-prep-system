/**
 * Tầng gọi API cho phân hệ Đánh giá trình độ đầu vào 11 câu (`placement/`).
 * - Vai trò: Đóng gói mọi HTTP request tới `/api/danh-gia-dau-vao/*`.
 * - Được gọi bởi: `PlacementTestPage.jsx`, `PlacementResultPage.jsx`, `StudentLayout.jsx`.
 */
import { http } from "../../../shared/api/httpClient.js";

export const getPlacementGate = (token, signal) =>
  http.get("/api/danh-gia-dau-vao/trang-thai", { token, signal });

export const startPlacement = (token) =>
  http.post("/api/danh-gia-dau-vao/bat-dau", undefined, { token });

export const skipPlacement = (token) =>
  http.post("/api/danh-gia-dau-vao/bo-qua", undefined, { token });

export const getPlacementSession = (token, luotId, signal) =>
  http.get(`/api/danh-gia-dau-vao/luot/${luotId}`, { token, signal });

export const submitPlacementStep = (token, luotId, body) =>
  http.post(`/api/danh-gia-dau-vao/luot/${luotId}/tra-loi`, body, { token });

export const reportBrokenAudio = (token, luotId, cauHoiId) =>
  http.post(`/api/danh-gia-dau-vao/luot/${luotId}/bao-loi-am-thanh`, { cau_hoi_id: cauHoiId }, { token });

export const analyzePlacement = (token, luotId) =>
  http.post(`/api/danh-gia-dau-vao/luot/${luotId}/phan-tich`, undefined, { token });

export const getPlacementResult = (token, luotId, signal) =>
  http.get(`/api/danh-gia-dau-vao/luot/${luotId}/ket-qua`, { token, signal });

export const askPlacementXiang = (token, luotId, cauHoiId, tinNhan) =>
  http.post(`/api/danh-gia-dau-vao/luot/${luotId}/hoi-xiang`, { cau_hoi_id: cauHoiId, tin_nhan: tinNhan }, { token });
