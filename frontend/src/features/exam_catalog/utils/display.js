// Chữ số Hán và lớp màu cho từng cấp; kỹ năng theo cấu trúc đề chuẩn HSK 3.0 (Viết bắt đầu từ HSK 2)
export const ZH_NUM = ["", "一", "二", "三", "四"];
export const levelClass = (n) => `lv-c${n}`;
export const levelSkills = (n) => (n >= 2 ? "Nghe · Đọc · Viết" : "Nghe · Đọc");

export function examSkills(exam) {
  return [exam.so_nghe > 0 && "Nghe", exam.so_doc > 0 && "Đọc", exam.so_viet > 0 && "Viết"].filter(Boolean).join(" · ");
}
