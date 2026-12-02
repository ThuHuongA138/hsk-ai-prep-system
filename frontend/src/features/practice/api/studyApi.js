import { http } from "../../../shared/api/httpClient.js";

export const getStudyOverview = (token, signal) =>
  http.get("/api/hoc-bai/tong-quan", { token, signal });

export const getZeroLesson = (token, baiSo, signal) =>
  http.get(`/api/hoc-bai/nhap-mon/${baiSo}`, { token, signal });

export const getHskStudyLesson = (token, capDoId, baiSo, signal) =>
  http.get(`/api/hoc-bai/cap/${capDoId}/bai/${baiSo}`, { token, signal });

export const completeStudyLesson = (token, body) =>
  http.post("/api/hoc-bai/hoan-thanh", body, { token });

export const getSpeakingFeedback = (token, body) =>
  http.post("/api/hoc-bai/gop-y-noi", body, { token });

export async function checkSpeakingAudio(token, formData) {
  const headers = { Accept: "application/json" };
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch("/api/hoc-bai/kiem-tra-noi", {
    method: "POST",
    headers,
    body: formData,
  });
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    throw new Error(data?.detail || "Chưa phân tích được bản ghi âm");
  }
  return data;
}

export async function askStudyByVoice(token, formData) {
  const headers = { Accept: "application/json" };
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch("/api/hoc-bai/hoi-bang-giong", {
    method: "POST",
    headers,
    body: formData,
  });
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    throw new Error(data?.detail || "Chưa nghe được câu hỏi giọng nói");
  }
  return data;
}

export const askStudyAi = (token, nguCanh, tinNhan, chiTiet = null) =>
  http.post(
    "/api/hoc-bai/hoi-dap",
    chiTiet ? { ngu_canh: nguCanh, chi_tiet: chiTiet, tin_nhan: tinNhan } : { ngu_canh: nguCanh, tin_nhan: tinNhan },
    { token }
  );

export const aiVoiceUrl = (text) => `/api/hoc-bai/giong-ai?text=${encodeURIComponent(text)}&v=6`;
