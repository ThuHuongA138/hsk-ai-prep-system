import { http } from "../../../shared/api/httpClient.js";

export async function register(hoTen, email, password) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 15_000);

  try {
    const result = await http.post(
      "/api/auth/register",
      { ho_ten: hoTen, email, password },
      { signal: controller.signal },
    );
    controller.signal.throwIfAborted();
    return result;
  } catch (error) {
    if (controller.signal.aborted) {
      throw new Error("Máy chủ chưa phản hồi sau 15 giây. Hãy kiểm tra email xác minh trước khi thử lại.");
    }
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}
