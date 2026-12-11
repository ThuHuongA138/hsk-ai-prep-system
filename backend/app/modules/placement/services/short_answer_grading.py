"""Chấm nhị phân câu trả lời tự luận ngắn cho đánh giá đầu vào."""
import re
import unicodedata

_PUNCT = re.compile(r"[\s　.,!?;:'\"“”‘’。，！？；：、（）()《》…·-]+")


def normalize_vi(value: str | None) -> str:
    """Chuẩn hoá câu trả lời: gộp Unicode, bỏ dấu câu và khoảng trắng, chuyển chữ thường."""
    if not value:
        return ""
    return _PUNCT.sub("", unicodedata.normalize("NFKC", str(value))).lower()


def strip_diacritics(value: str) -> str:
    """Bỏ dấu tiếng Việt nhưng GIỮ khoảng trắng giữa các từ (để tách token khi so khớp)."""
    text = unicodedata.normalize("NFD", str(value or ""))
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    text = text.replace("đ", "d").replace("Đ", "D").lower()
    text = _PUNCT.sub(" ", text)
    return " ".join(text.split())


def matches_variants(answer: str | None, variants: list[str] | tuple[str, ...]) -> bool:
    """Khớp đáp án đã duyệt sau khi chuẩn hóa dấu câu và chữ hoa."""
    given = normalize_vi(answer)
    if not given:
        return False
    given_flat = normalize_vi(strip_diacritics(answer))
    for variant in variants or ():
        if not variant:
            continue
        if given == normalize_vi(variant):
            return True
        if given_flat and given_flat == normalize_vi(strip_diacritics(variant)):
            return True
    return False
