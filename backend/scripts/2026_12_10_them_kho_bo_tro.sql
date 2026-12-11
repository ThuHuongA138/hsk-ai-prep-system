ALTER TABLE bo_de
  ADD COLUMN loai_chu_de ENUM('chinh','bo_tro') NOT NULL DEFAULT 'chinh' AFTER loai;
