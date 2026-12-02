import { http } from "../../../shared/api/httpClient.js";

// Công khai: từ vựng đã xuất bản + dịch nguyên câu (mục 3.2)
export const searchAll = (q, signal) => http.get(`/api/tim-kiem?q=${encodeURIComponent(q)}`, { signal });

export const translateSentence = (vanBan, signal) =>
  http.post("/api/tim-kiem/dich-cau", { van_ban: vanBan }, { signal });

export const pronounceUrl = (text) => `/api/tim-kiem/phat-am?text=${encodeURIComponent(text)}`;
