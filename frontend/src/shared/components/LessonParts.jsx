// Thành phần hiển thị câu hỏi và phương án dùng chung cho Ôn luyện, Vượt chủ đề và Sổ tay.
import HanziText from "./HanziText.jsx";
import { mediaUrl, splitOption } from "../utils/format.js";

export const SKILL = { nghe: "Nghe", doc: "Đọc", viet: "Viết", tu_vung: "Từ vựng" };
export const CHOICE = ["chon_mot", "dung_sai", "chon_bo_chung"];
export const LATIN = /[A-Za-zÀ-ỹ]/;

export function instruction(q, skill) {
  if (q.dang === "dung_sai") return "Đúng hay sai?";
  if (q.dang === "dien_chu") return "Điền vào chỗ trống";
  if (q.dang === "sap_xep") return "Sắp xếp thành câu đúng";
  if (q.dang === "dich_cau") return "Dịch sang tiếng Trung";
  if (skill === "tu_vung") return LATIN.test(q.noi_dung || "") ? "Chọn từ đúng" : "Chọn nghĩa của từ";
  if (skill === "nghe") return "Nghe và chọn đáp án đúng";
  return "Chọn đáp án đúng";
}

// Trích xuất mảng tin nhắn từ tham số gọi lại của XiangChat
export function pickMessages(args) {
  for (const a of args) {
    if (Array.isArray(a)) return a;
    if (a && typeof a === "object" && Array.isArray(a.tin_nhan)) return a.tin_nhan;
  }
  return [];
}

export function Option({ option }) {
  const { text, pinyin } = splitOption(option.noi_dung);
  return (
    <>
      {option.tep_hinh && <img src={mediaUrl(option.tep_hinh)} alt="" />}
      {text && (LATIN.test(text) && !pinyin ? <span>{text}</span> : <HanziText text={text} pinyin={pinyin} />)}
    </>
  );
}
