-- Kiem tra cot nguoi_tao_id cua nhom_kien_thuc chua co du lieu truoc khi chay.
ALTER TABLE nhom_kien_thuc
  DROP FOREIGN KEY fk_nkt_dm_nguoi_tao,
  DROP COLUMN nguoi_tao_id;

UPDATE cap_do
SET diem_toi_da_thi = 300, diem_dat_thi = 180
WHERE ma = 'HSK2';
