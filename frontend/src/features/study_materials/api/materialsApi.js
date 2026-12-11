import { HttpError, http } from "../../../shared/api/httpClient.js";

export const listMaterials = (token, signal) => http.get("/api/tai-lieu", { token, signal });
export const listExternal = (token, signal) => http.get("/api/tai-lieu/lien-ket", { token, signal });

// Tài liệu đang đăng lưu riêng, cần đăng nhập: tải dạng blob kèm token rồi tạo URL tạm để xem
export async function fetchMaterialUrl(token, id, signal) {
  let response;
  try {
    response = await fetch(`/api/tai-lieu/${id}/tep`, {
      headers: { Authorization: `Bearer ${token}` },
      signal,
    });
  } catch (err) {
    if (err?.name === "AbortError") throw err;
    throw new HttpError(0, "Không kết nối được máy chủ");
  }
  if (!response.ok) throw new HttpError(response.status, "Không mở được tài liệu");
  return URL.createObjectURL(await response.blob());
}

export async function openMaterialInTab(token, id) {
  const tab = window.open("", "_blank");
  if (tab) tab.opener = null;
  try {
    const url = await fetchMaterialUrl(token, id);
    if (tab) tab.location.href = url;
    else window.location.href = url;
  } catch (err) {
    tab?.close();
    throw err;
  }
}
