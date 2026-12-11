-- =====================================================================
-- Migration chuan hoa 3NF & don bang/cot thua (21 bang -> 20 bang)
-- Sao luu CSDL truoc khi chay (vd: mysqldump -u root xianglingo > backup.sql)
-- =====================================================================

SET NAMES utf8mb4;
SET time_zone = '+07:00';

DELIMITER $$

DROP PROCEDURE IF EXISTS migrate_3nf_20_bang$$
CREATE PROCEDURE migrate_3nf_20_bang()
BEGIN
  -- 1. Chan an toan neu co du lieu bat thuong o cac cot sap xoa
  IF EXISTS (
    SELECT 1 FROM information_schema.TABLES
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'hoi_thoai'
  ) THEN
    IF EXISTS (
      SELECT 1 FROM tin_nhan t
      JOIN hoi_thoai h ON h.id = t.hoi_thoai_id
      WHERE h.cau_tra_loi_id IS NULL
    ) THEN
      SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Dung migration: co tin_nhan khong gan voi cau_tra_loi_id';
    END IF;
  END IF;

  IF EXISTS (
    SELECT 1 FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'bao_loi' AND COLUMN_NAME = 'bs_gui_luc'
  ) THEN
    IF EXISTS (SELECT 1 FROM bao_loi WHERE bs_gui_luc IS NOT NULL OR bs_ly_do IS NOT NULL) THEN
      SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Dung migration: bao_loi dang co du lieu bs_* can kiem tra';
    END IF;
  END IF;

  -- 2. Bu doi soat khoi_tao (5 nang luong) cho tai khoan bi thieu trong so cai
  INSERT INTO nhat_ky_thuong (nguoi_dung_id, ly_do, so_luong)
  SELECT n.id, 'khoi_tao', 5
  FROM nguoi_dung n
  LEFT JOIN (
    SELECT nguoi_dung_id, SUM(so_luong) AS cong
    FROM nhat_ky_thuong
    WHERE ly_do IN ('khoi_tao','nv_so_tay','nv_on_luyen','nv_thi_thu','hoi_ngay','thang_cap_nl','hoi_so_tay','thuong_cuoi_chu_de')
    GROUP BY nguoi_dung_id
  ) t ON t.nguoi_dung_id = n.id
  LEFT JOIN (
    SELECT l.nguoi_dung_id, SUM(a.nang_luong_tru) AS tru, SUM(a.nang_luong_hoan) AS hoan
    FROM cau_tra_loi a JOIN luot_lam l ON l.id = a.luot_lam_id
    GROUP BY l.nguoi_dung_id
  ) x ON x.nguoi_dung_id = n.id
  WHERE NOT EXISTS (
    SELECT 1 FROM nhat_ky_thuong k WHERE k.nguoi_dung_id = n.id AND k.ly_do = 'khoi_tao'
  )
    AND (n.nang_luong - (COALESCE(t.cong, 0) - COALESCE(x.tru, 0) + COALESCE(x.hoan, 0))) = 5;

  -- 3. Chuyen tin_nhan tham chieu truc tiep cau_tra_loi va bo bang trung gian hoi_thoai
  IF EXISTS (
    SELECT 1 FROM information_schema.TABLES
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'hoi_thoai'
  ) THEN
    IF NOT EXISTS (
      SELECT 1 FROM information_schema.COLUMNS
      WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'tin_nhan' AND COLUMN_NAME = 'cau_tra_loi_id'
    ) THEN
      ALTER TABLE tin_nhan ADD COLUMN cau_tra_loi_id BIGINT UNSIGNED NULL AFTER id;
    END IF;

    UPDATE tin_nhan t
    JOIN hoi_thoai h ON h.id = t.hoi_thoai_id
    SET t.cau_tra_loi_id = h.cau_tra_loi_id
    WHERE t.cau_tra_loi_id IS NULL;

    DELETE FROM tin_nhan WHERE cau_tra_loi_id IS NULL;

    IF EXISTS (
      SELECT 1 FROM information_schema.STATISTICS
      WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'tin_nhan' AND INDEX_NAME = 'uq_tin_nhan_dang_xu_ly'
    ) THEN
      ALTER TABLE tin_nhan DROP INDEX uq_tin_nhan_dang_xu_ly;
    END IF;

    IF EXISTS (
      SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
      WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'tin_nhan' AND CONSTRAINT_NAME = 'fk_tin_nhan_hoi_thoai'
    ) THEN
      ALTER TABLE tin_nhan DROP FOREIGN KEY fk_tin_nhan_hoi_thoai;
    END IF;

    IF EXISTS (
      SELECT 1 FROM information_schema.STATISTICS
      WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'tin_nhan' AND INDEX_NAME = 'ix_tin_nhan_hoi_thoai'
    ) THEN
      ALTER TABLE tin_nhan DROP INDEX ix_tin_nhan_hoi_thoai;
    END IF;

    ALTER TABLE tin_nhan
      MODIFY COLUMN cau_tra_loi_id BIGINT UNSIGNED NOT NULL,
      DROP COLUMN hoi_thoai_id,
      DROP COLUMN trang_thai,
      ADD KEY ix_tin_nhan_ctl (cau_tra_loi_id, tao_luc),
      ADD CONSTRAINT fk_tin_nhan_ctl FOREIGN KEY (cau_tra_loi_id) REFERENCES cau_tra_loi (id);

    DROP TABLE hoi_thoai;
  END IF;

  -- 4. Bo 8 cot lap bs_* tren bao_loi (chuan hoa 1NF/3NF) & bo sung chi muc + khoa ngoai con thieu
  IF EXISTS (
    SELECT 1 FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'bao_loi' AND COLUMN_NAME = 'bs_ly_do'
  ) THEN
    IF EXISTS (
      SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
      WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'bao_loi' AND CONSTRAINT_NAME = 'ck_bao_loi_bo_sung'
    ) THEN
      ALTER TABLE bao_loi DROP CHECK ck_bao_loi_bo_sung;
    END IF;
    IF EXISTS (
      SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
      WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'bao_loi' AND CONSTRAINT_NAME = 'ck_bao_loi_bs_xu_ly'
    ) THEN
      ALTER TABLE bao_loi DROP CHECK ck_bao_loi_bs_xu_ly;
    END IF;
    IF EXISTS (
      SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
      WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'bao_loi' AND CONSTRAINT_NAME = 'fk_bao_loi_bs_xu_ly'
    ) THEN
      ALTER TABLE bao_loi DROP FOREIGN KEY fk_bao_loi_bs_xu_ly;
    END IF;
    IF EXISTS (
      SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
      WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'bao_loi' AND CONSTRAINT_NAME = 'fk_bao_loi_bs_lan_ket_qua'
    ) THEN
      ALTER TABLE bao_loi DROP FOREIGN KEY fk_bao_loi_bs_lan_ket_qua;
    END IF;

    ALTER TABLE bao_loi
      DROP COLUMN bs_ly_do,
      DROP COLUMN bs_gui_luc,
      DROP COLUMN bs_nguoi_xu_ly_id,
      DROP COLUMN bs_nhan_luc,
      DROP COLUMN bs_xu_ly_luc,
      DROP COLUMN bs_ket_luan,
      DROP COLUMN bs_phan_hoi,
      DROP COLUMN bs_lan_ket_qua;
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'bao_loi' AND INDEX_NAME = 'ix_bao_loi_xu_ly'
  ) THEN
    ALTER TABLE bao_loi ADD KEY ix_bao_loi_xu_ly (xu_ly_luc, loai);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'bao_loi' AND CONSTRAINT_NAME = 'fk_bao_loi_ctl'
  ) THEN
    ALTER TABLE bao_loi ADD CONSTRAINT fk_bao_loi_ctl FOREIGN KEY (cau_tra_loi_id) REFERENCES cau_tra_loi (id);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'bao_loi' AND CONSTRAINT_NAME = 'fk_bao_loi_xu_ly'
  ) THEN
    ALTER TABLE bao_loi ADD CONSTRAINT fk_bao_loi_xu_ly FOREIGN KEY (nguoi_xu_ly_id) REFERENCES nguoi_dung (id);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'bao_loi' AND CONSTRAINT_NAME = 'fk_bao_loi_lan_bi_bao'
  ) THEN
    ALTER TABLE bao_loi ADD CONSTRAINT fk_bao_loi_lan_bi_bao FOREIGN KEY (cau_tra_loi_id, lan_bi_bao) REFERENCES ket_qua_cham (cau_tra_loi_id, lan);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'bao_loi' AND CONSTRAINT_NAME = 'fk_bao_loi_lan_ket_qua'
  ) THEN
    ALTER TABLE bao_loi ADD CONSTRAINT fk_bao_loi_lan_ket_qua FOREIGN KEY (cau_tra_loi_id, lan_ket_qua) REFERENCES ket_qua_cham (cau_tra_loi_id, lan);
  END IF;

  -- 5. Bo cot bac cau cau_tra_loi.cap_tham_do_id (chuan hoa 3NF)
  IF EXISTS (
    SELECT 1 FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'cau_tra_loi' AND COLUMN_NAME = 'cap_tham_do_id'
  ) THEN
    IF EXISTS (
      SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
      WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'cau_tra_loi' AND CONSTRAINT_NAME = 'fk_ctl_cap_tham_do'
    ) THEN
      ALTER TABLE cau_tra_loi DROP FOREIGN KEY fk_ctl_cap_tham_do;
    END IF;
    ALTER TABLE cau_tra_loi DROP COLUMN cap_tham_do_id;
  END IF;

  -- 6. Bo cot du goi_y_lo_trinh.nhom_kien_thuc_id
  IF EXISTS (
    SELECT 1 FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'goi_y_lo_trinh' AND COLUMN_NAME = 'nhom_kien_thuc_id'
  ) THEN
    IF EXISTS (
      SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
      WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'goi_y_lo_trinh' AND CONSTRAINT_NAME = 'fk_goi_y_nhom'
    ) THEN
      ALTER TABLE goi_y_lo_trinh DROP FOREIGN KEY fk_goi_y_nhom;
    END IF;
    ALTER TABLE goi_y_lo_trinh DROP COLUMN nhom_kien_thuc_id;
  END IF;

  -- 7. Bo cot du ket_qua_cham.mo_hinh va cap nhat view v_ket_qua_hien_hanh
  CREATE OR REPLACE VIEW v_ket_qua_hien_hanh AS
  SELECT k.id,
         k.cau_tra_loi_id,
         k.lan,
         k.nguon,
         k.trang_thai,
         k.phien_ban_luu,
         k.diem,
         k.nhan_xet,
         k.cau_sua,
         k.ly_do_sua,
         k.nguoi_cham_id,
         k.tao_luc
  FROM ket_qua_cham k
  JOIN (SELECT cau_tra_loi_id, MAX(lan) AS lan
        FROM ket_qua_cham
        WHERE trang_thai = 'hoan_tat'
        GROUP BY cau_tra_loi_id) m
    ON m.cau_tra_loi_id = k.cau_tra_loi_id AND m.lan = k.lan;

  IF EXISTS (
    SELECT 1 FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'ket_qua_cham' AND COLUMN_NAME = 'mo_hinh'
  ) THEN
    ALTER TABLE ket_qua_cham DROP COLUMN mo_hinh;
  END IF;

  -- 8. Bo cot chi ghi khong doc tren nguoi_dung va cau_hoi + them CHECK con thieu
  IF EXISTS (
    SELECT 1 FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'nguoi_dung' AND COLUMN_NAME = 'ks_cap_nhat_luc'
  ) THEN
    ALTER TABLE nguoi_dung DROP COLUMN ks_cap_nhat_luc;
  END IF;

  UPDATE nguoi_dung SET xm_gui_luc = NULL WHERE xm_token_bam IS NULL AND xm_gui_luc IS NOT NULL;
  UPDATE nguoi_dung SET dl_gui_luc = NULL WHERE dl_token_bam IS NULL AND dl_gui_luc IS NOT NULL;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'nguoi_dung' AND CONSTRAINT_NAME = 'ck_nguoi_dung_token'
  ) THEN
    ALTER TABLE nguoi_dung
      ADD CONSTRAINT ck_nguoi_dung_token CHECK (
        (xm_gui_luc IS NULL OR xm_token_bam IS NOT NULL)
        AND (dl_gui_luc IS NULL OR dl_token_bam IS NOT NULL));
  END IF;

  IF EXISTS (
    SELECT 1 FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'cau_hoi' AND COLUMN_NAME = 'duyet_luc'
  ) THEN
    IF EXISTS (
      SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
      WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'cau_hoi' AND CONSTRAINT_NAME = 'ck_cau_hoi_duyet'
    ) THEN
      ALTER TABLE cau_hoi DROP CHECK ck_cau_hoi_duyet;
    END IF;
    IF EXISTS (
      SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
      WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'cau_hoi' AND CONSTRAINT_NAME = 'fk_cau_hoi_nguoi_duyet'
    ) THEN
      ALTER TABLE cau_hoi DROP FOREIGN KEY fk_cau_hoi_nguoi_duyet;
    END IF;
    ALTER TABLE cau_hoi
      DROP COLUMN nguoi_duyet_id,
      DROP COLUMN duyet_luc;
  END IF;

  UPDATE cau_hoi SET goi_y_2 = NULL WHERE goi_y IS NULL AND goi_y_2 IS NOT NULL;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'cau_hoi' AND CONSTRAINT_NAME = 'ck_cau_hoi_goi_y'
  ) THEN
    ALTER TABLE cau_hoi ADD CONSTRAINT ck_cau_hoi_goi_y CHECK (goi_y_2 IS NULL OR goi_y IS NOT NULL);
  END IF;

  -- 9. Bo sung CHECK, chi muc va khoa ngoai con thieu cho phuong_an, tu_vung, bo_de, nhat_ky_thuong
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'phuong_an' AND CONSTRAINT_NAME = 'fk_phuong_an_cau_hoi'
  ) THEN
    ALTER TABLE phuong_an ADD CONSTRAINT fk_phuong_an_cau_hoi FOREIGN KEY (cau_hoi_id) REFERENCES cau_hoi (id);
  END IF;

  UPDATE tu_vung SET vd_pinyin = NULL, vd_nghia = NULL, vd_audio = NULL WHERE vd_cau IS NULL;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'tu_vung' AND CONSTRAINT_NAME = 'ck_tu_vung_vi_du'
  ) THEN
    ALTER TABLE tu_vung
      ADD CONSTRAINT ck_tu_vung_vi_du CHECK (
        vd_cau IS NOT NULL OR (vd_pinyin IS NULL AND vd_nghia IS NULL AND vd_audio IS NULL));
  END IF;

  UPDATE bo_de SET loai_chu_de = 'chinh' WHERE loai <> 'chu_de' AND loai_chu_de <> 'chinh';
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'bo_de' AND CONSTRAINT_NAME = 'ck_bo_de_loai_chu_de'
  ) THEN
    ALTER TABLE bo_de ADD CONSTRAINT ck_bo_de_loai_chu_de CHECK (loai = 'chu_de' OR loai_chu_de = 'chinh');
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'nhat_ky_thuong' AND INDEX_NAME = 'ix_nkt_nguoi'
  ) THEN
    ALTER TABLE nhat_ky_thuong ADD KEY ix_nkt_nguoi (nguoi_dung_id, tao_luc);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'nhat_ky_thuong' AND INDEX_NAME = 'ix_nkt_luot'
  ) THEN
    ALTER TABLE nhat_ky_thuong ADD KEY ix_nkt_luot (luot_lam_id);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'nhat_ky_thuong' AND INDEX_NAME = 'uq_nkt_nhiem_vu_ngay'
  ) THEN
    CREATE UNIQUE INDEX uq_nkt_nhiem_vu_ngay
      ON nhat_ky_thuong (nguoi_dung_id, ly_do,
         ((CASE WHEN ly_do IN ('nv_so_tay','nv_on_luyen','nv_thi_thu','hoi_ngay') THEN DATE(tao_luc) END)));
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'nhat_ky_thuong' AND INDEX_NAME = 'uq_nkt_hoi_luot'
  ) THEN
    CREATE UNIQUE INDEX uq_nkt_hoi_luot
      ON nhat_ky_thuong (nguoi_dung_id, ly_do,
         ((CASE WHEN ly_do IN ('hoi_so_tay','thuong_cuoi_chu_de') THEN luot_lam_id END)));
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'nhat_ky_thuong' AND CONSTRAINT_NAME = 'ck_nkt_so_luong'
  ) THEN
    ALTER TABLE nhat_ky_thuong ADD CONSTRAINT ck_nkt_so_luong CHECK (so_luong > 0);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'nhat_ky_thuong' AND CONSTRAINT_NAME = 'ck_nkt_luot'
  ) THEN
    ALTER TABLE nhat_ky_thuong
      ADD CONSTRAINT ck_nkt_luot CHECK (
        ly_do NOT IN ('hoi_so_tay','thuong_cuoi_chu_de') OR luot_lam_id IS NOT NULL);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'nhat_ky_thuong' AND CONSTRAINT_NAME = 'fk_nkt_nguoi'
  ) THEN
    ALTER TABLE nhat_ky_thuong ADD CONSTRAINT fk_nkt_nguoi FOREIGN KEY (nguoi_dung_id) REFERENCES nguoi_dung (id);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'nhat_ky_thuong' AND CONSTRAINT_NAME = 'fk_nkt_luot'
  ) THEN
    ALTER TABLE nhat_ky_thuong ADD CONSTRAINT fk_nkt_luot FOREIGN KEY (luot_lam_id) REFERENCES luot_lam (id);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'nhat_ky_thuong' AND CONSTRAINT_NAME = 'fk_nkt_bo_de_goc'
  ) THEN
    ALTER TABLE nhat_ky_thuong ADD CONSTRAINT fk_nkt_bo_de_goc FOREIGN KEY (bo_de_goc_id) REFERENCES bo_de (id);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'nhat_ky_thuong' AND CONSTRAINT_NAME = 'fk_nkt_cau_hoi_goc'
  ) THEN
    ALTER TABLE nhat_ky_thuong ADD CONSTRAINT fk_nkt_cau_hoi_goc FOREIGN KEY (cau_hoi_goc_id) REFERENCES cau_hoi (id);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'nhat_ky_thuong' AND CONSTRAINT_NAME = 'fk_nkt_cap'
  ) THEN
    ALTER TABLE nhat_ky_thuong ADD CONSTRAINT fk_nkt_cap FOREIGN KEY (cap_do_id) REFERENCES cap_do (id);
  END IF;

  -- 10. Chuan hoa luot_lam (xoa gia tri enum thua, don luot trung, siet UNIQUE + FK)
  UPDATE luot_lam SET trang_thai = 'da_bo' WHERE trang_thai = 'tam_dung';
  UPDATE luot_lam SET ly_do_nop = 'nop_tay' WHERE ly_do_nop = 'vi_pham';
  UPDATE luot_lam SET nop_luc = NULL, ly_do_nop = NULL WHERE trang_thai <> 'da_nop' AND nop_luc IS NOT NULL;
  UPDATE luot_lam SET ap_dung_luc = NULL WHERE trang_thai <> 'da_nop' AND ap_dung_luc IS NOT NULL;

  UPDATE luot_lam l
  JOIN (
    SELECT id FROM (
      SELECT id,
             ROW_NUMBER() OVER (
               PARTITION BY nguoi_dung_id,
                            CONCAT_WS(':', COALESCE(bo_de_id, 0), COALESCE(loai_boc_cau, ''),
                                      COALESCE(chu_de_dich_id, 0),
                                      CASE WHEN loai_boc_cau IN ('bat_dau_cap','vuot_chang')
                                           THEN CONCAT(cap_do_id, ':', ky_nang) ELSE '' END)
               ORDER BY id DESC
             ) AS rn
      FROM luot_lam
      WHERE trang_thai = 'dang_lam'
    ) x WHERE x.rn > 1
  ) dup ON dup.id = l.id
  SET l.trang_thai = 'da_bo';

  IF EXISTS (
    SELECT 1 FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'luot_lam' AND INDEX_NAME = 'uq_luot_lam_dang_lam'
  ) THEN
    ALTER TABLE luot_lam DROP INDEX uq_luot_lam_dang_lam;
  END IF;

  IF EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'luot_lam' AND CONSTRAINT_NAME = 'ck_luot_lam_da_nop'
  ) THEN
    ALTER TABLE luot_lam DROP CHECK ck_luot_lam_da_nop;
  END IF;

  ALTER TABLE luot_lam
    MODIFY COLUMN trang_thai ENUM('dang_lam','da_nop','da_bo') NOT NULL DEFAULT 'dang_lam',
    MODIFY COLUMN ly_do_nop ENUM('nop_tay','het_gio') NULL,
    ADD CONSTRAINT ck_luot_lam_da_nop CHECK (
      (trang_thai = 'da_nop' AND nop_luc IS NOT NULL)
      OR (trang_thai <> 'da_nop' AND nop_luc IS NULL));

  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'luot_lam' AND CONSTRAINT_NAME = 'ck_luot_lam_ap_dung'
  ) THEN
    ALTER TABLE luot_lam ADD CONSTRAINT ck_luot_lam_ap_dung CHECK (ap_dung_luc IS NULL OR trang_thai = 'da_nop');
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'luot_lam' AND INDEX_NAME = 'ix_luot_lam_nguoi'
  ) THEN
    ALTER TABLE luot_lam ADD KEY ix_luot_lam_nguoi (nguoi_dung_id, bat_dau_luc);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'luot_lam' AND INDEX_NAME = 'ix_luot_lam_bo_de'
  ) THEN
    ALTER TABLE luot_lam ADD KEY ix_luot_lam_bo_de (bo_de_id);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'luot_lam' AND CONSTRAINT_NAME = 'fk_luot_lam_nguoi'
  ) THEN
    ALTER TABLE luot_lam ADD CONSTRAINT fk_luot_lam_nguoi FOREIGN KEY (nguoi_dung_id) REFERENCES nguoi_dung (id);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'luot_lam' AND CONSTRAINT_NAME = 'fk_luot_lam_bo_de'
  ) THEN
    ALTER TABLE luot_lam ADD CONSTRAINT fk_luot_lam_bo_de FOREIGN KEY (bo_de_id) REFERENCES bo_de (id);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'luot_lam' AND CONSTRAINT_NAME = 'fk_luot_lam_chu_de_dich'
  ) THEN
    ALTER TABLE luot_lam ADD CONSTRAINT fk_luot_lam_chu_de_dich FOREIGN KEY (chu_de_dich_id) REFERENCES bo_de (id);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'luot_lam' AND CONSTRAINT_NAME = 'fk_luot_lam_cap'
  ) THEN
    ALTER TABLE luot_lam ADD CONSTRAINT fk_luot_lam_cap FOREIGN KEY (cap_do_id) REFERENCES cap_do (id);
  END IF;

  CREATE UNIQUE INDEX uq_luot_lam_dang_lam
    ON luot_lam (
      nguoi_dung_id,
      ((CASE WHEN trang_thai = 'dang_lam' THEN
          CONCAT_WS(':', COALESCE(bo_de_id, 0), COALESCE(loai_boc_cau, ''),
                    COALESCE(chu_de_dich_id, 0),
                    CASE WHEN loai_boc_cau IN ('bat_dau_cap','vuot_chang')
                         THEN CONCAT(cap_do_id, ':', ky_nang) ELSE '' END)
        END))
    );
END$$

DELIMITER ;

CALL migrate_3nf_20_bang();
DROP PROCEDURE migrate_3nf_20_bang;
