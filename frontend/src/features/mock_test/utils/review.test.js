// Chạy: node --test frontend/src/features/mock_test/utils/review.test.js
import assert from "node:assert/strict";
import test from "node:test";

import { countReview, filterReviewItems } from "./review.js";

const items = [
  { so_cau: 0, la_cau_vi_du: true, ket_qua: null },
  { so_cau: 1, ket_qua: { dung: true } },
  { so_cau: 2, ket_qua: { dung: false } },
  { so_cau: 3, ket_qua: { dung: null } }, // câu Viết chờ chấm
  { so_cau: 4, ket_qua: { dung: false } },
];

const nos = (list) => list.map((i) => i.so_cau);

test("Câu sai chỉ gồm câu đã chấm và sai, không gồm câu chờ chấm", () => {
  assert.deepEqual(nos(filterReviewItems(items, "wrong")), [2, 4]);
});

test("Câu đạt chỉ gồm câu dung = true", () => {
  assert.deepEqual(nos(filterReviewItems(items, "correct")), [1]);
});

test("Tất cả giữ nguyên danh sách", () => {
  assert.equal(filterReviewItems(items, "all").length, items.length);
});

test("Đếm tách riêng câu chờ chấm", () => {
  assert.deepEqual(countReview(items), { total: 4, correct: 1, wrong: 2, pending: 1 });
});
