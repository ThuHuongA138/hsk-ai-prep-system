-- =====================================================================
-- 2026-11-29: GHI NHAN THU BAI THI THU VI VI PHAM GIAM SAT
--   Them gia tri 'vi_pham' vao luot_lam.ly_do_nop: bai bi thu khi hoc vien
--   chuyen tab / thu nho cua so du 3 lan (truoc day ghi nham la 'nop_tay').
--   Chay mot lan tren CSDL dang co du lieu; an toan khi chay lai.
-- =====================================================================
ALTER TABLE luot_lam
  MODIFY COLUMN ly_do_nop ENUM('nop_tay','het_gio','vi_pham') NULL;
