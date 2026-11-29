// Trạng thái một câu trên Phiếu báo điểm: "correct" (dung = true), "wrong" (dung = false),
// "pending" (dung = null — câu Viết đang chờ chấm, không tính là sai)
export function reviewStatus(item) {
  const dung = item.ket_qua?.dung;
  if (dung === true) return "correct";
  if (dung === false) return "wrong";
  return "pending";
}

// Câu hiển thị theo bộ lọc "all" | "wrong" | "correct" (bộ lọc wrong/correct bỏ câu ví dụ)
export function filterReviewItems(items, filter) {
  if (filter === "all") return items;
  return items.filter((it) => !it.la_cau_vi_du && reviewStatus(it) === filter);
}

// Đếm câu tính điểm theo trạng thái
export function countReview(items) {
  const counts = { total: 0, correct: 0, wrong: 0, pending: 0 };
  for (const it of items) {
    if (it.la_cau_vi_du) continue;
    counts.total += 1;
    counts[reviewStatus(it)] += 1;
  }
  return counts;
}
