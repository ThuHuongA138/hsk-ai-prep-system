export function searchErrorFor(q) {
  if (!q) return "Nhập tên hoặc email để tìm kiếm.";
  if ([...q].length > 100) return "Từ khóa tìm kiếm tối đa 100 ký tự.";
  if (/[^\p{L}\p{M}\p{N} ._@+'-]/u.test(q) || !/[\p{L}\p{N}]/u.test(q)) {
    return "Từ khóa tìm kiếm chứa ký tự không hợp lệ.";
  }
  return "";
}
