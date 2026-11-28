// Khóa cố định Giao diện Sáng chuẩn của hệ thống (rõ nét chữ Hán & Pinyin trên mọi màn hình/máy chiếu).
const KEY = "xianglingo-theme";

export function readTheme() {
  try {
    localStorage.removeItem(KEY);
  } catch { /* bỏ qua nếu trình duyệt chặn lưu trữ */ }
  return "light";
}

export function applyTheme() {
  document.documentElement.dataset.theme = "light";
}

export function setTheme() {
  applyTheme();
}

export function useTheme() {
  return ["light", () => {}];
}
