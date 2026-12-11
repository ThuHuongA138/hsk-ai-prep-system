-- Doi ten bang trong CSDL hien co truoc khi chay backend moi.
RENAME TABLE
  bo_de_cau_hoi TO noi_dung_luyen_thi_cau_hoi,
  nhat_ky_thuong TO nhat_ky_nang_luong_kinh_nghiem,
  phuong_an TO lua_chon_va_dap_an,
  bao_loi TO bao_loi_va_phuc_khao,
  so_tay TO so_tay_cau_sai,
  tin_nhan TO tin_nhan_hoi_xiang,
  ket_qua_cham TO ket_qua_cham_cau_tra_loi,
  ket_qua_dau_vao TO ket_qua_xep_cap_dau_vao;

-- MySQL khong tu cap nhat dinh nghia view khi doi ten bang.
CREATE OR REPLACE VIEW v_ket_qua_hien_hanh AS
SELECT k.id, k.cau_tra_loi_id, k.lan, k.nguon, k.trang_thai,
       k.phien_ban_luu, k.diem, k.nhan_xet, k.cau_sua,
       k.ly_do_sua, k.nguoi_cham_id, k.tao_luc
FROM ket_qua_cham_cau_tra_loi k
JOIN (SELECT cau_tra_loi_id, MAX(lan) AS lan
      FROM ket_qua_cham_cau_tra_loi
      WHERE trang_thai = 'hoan_tat'
      GROUP BY cau_tra_loi_id) m
  ON m.cau_tra_loi_id = k.cau_tra_loi_id AND m.lan = k.lan;
