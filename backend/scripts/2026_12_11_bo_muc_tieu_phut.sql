-- Sao luu id va ks_phut_moi_ngay cua cac hang co gia tri truoc khi chay.
ALTER TABLE nguoi_dung
  DROP CHECK ck_nguoi_dung_phut,
  DROP COLUMN ks_phut_moi_ngay;
