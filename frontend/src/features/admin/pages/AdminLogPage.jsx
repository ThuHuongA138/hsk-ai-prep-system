import { useState } from "react";

import { useRequest } from "../../../shared/api/useRequest.js";
import Icon from "../../../shared/components/Icon.jsx";
import { useAuth } from "../../auth/context/AuthContext.jsx";
import "../../lecturer/styles/lecturer.css";
import { listAdminLogs } from "../api/adminApi.js";
import "../styles/admin.css";
import { ACTION_NAME, fmtTime, logText } from "../utils/labels.js";
import { searchErrorFor } from "../utils/search.js";

// Nhật ký quản trị: ai làm gì, với tài khoản nào, cũ → mới, khi nào
export default function AdminLogPage() {
  const { token } = useAuth();
  const [filters, setFilters] = useState({ hanh_dong: "", q: "" });
  const [search, setSearch] = useState("");
  const [searchError, setSearchError] = useState("");
  const [reloadKey, setReloadKey] = useState(0);
  const { data, error, loading } = useRequest((signal) => listAdminLogs(token, filters, signal), [token, JSON.stringify(filters), reloadKey]);
  const filtered = Boolean(filters.q || filters.hanh_dong);

  function submitSearch(e) {
    e.preventDefault();
    const q = search.trim();
    const validationError = searchErrorFor(q);
    setSearchError(validationError);
    if (validationError) return;
    setFilters((f) => ({ ...f, q }));
    setReloadKey((k) => k + 1);
  }

  function changeSearch(e) {
    const value = e.target.value;
    setSearch(value);
    setSearchError("");
    if (!value && filters.q) setFilters((f) => ({ ...f, q: "" }));
  }

  return (
    <section className="lv-page">
      <div className="lv-page__intro">
        <h1>Nhật ký quản trị</h1>
        <p>Mỗi lần khóa, mở khóa, đổi vai trò đều được ghi lại (100 dòng mới nhất).</p>
      </div>
      <div className="lv-filters">
        <form className="lv-searchbox ad-search" role="search" onSubmit={submitSearch}>
          <Icon name="search" />
          <input type="search" placeholder="Tìm theo tên hoặc email" value={search} aria-label="Tìm trong nhật ký"
            aria-invalid={Boolean(searchError)} aria-describedby={searchError ? "ad-log-search-error" : undefined}
            onChange={changeSearch} />
          <button type="submit" className="xbtn">Tìm kiếm</button>
        </form>
        <select aria-label="Thao tác" value={filters.hanh_dong} onChange={(e) => setFilters((f) => ({ ...f, hanh_dong: e.target.value }))}>
          <option value="">Mọi thao tác</option>
          {Object.entries(ACTION_NAME).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
      </div>
      {searchError && <p id="ad-log-search-error" role="alert" className="lv-alert">{searchError}</p>}
      {error && <p role="alert" className="lv-alert">{error}</p>}
      {filtered && !loading && data?.length > 0 && (
        <p role="status" className="lv-muted">Hiển thị {data.length} bản ghi phù hợp.</p>
      )}
      <div className="lv-table">
        <div className="lv-tr lv-tr--head ad-log-grid" aria-hidden="true">
          <span>Thời điểm</span><span>Thao tác</span><span>Tài khoản bị tác động</span><span>Cũ → mới</span><span>Người thao tác · lý do</span>
        </div>
        {loading && <p className="lv-empty">Đang tải…</p>}
        {!loading && data?.length === 0 && (
          <p className="lv-empty" role="status">{filtered ? "Không tìm thấy bản ghi phù hợp." : "Chưa có thao tác nào."}</p>
        )}
        {!loading && data?.map((r) => (
          <div className="lv-tr ad-log-grid" key={r.id}>
            <span><span className="lv-cell-label">Thời điểm</span>{fmtTime(r.tao_luc)}</span>
            <span><span className="lv-cell-label">Thao tác</span><b>{ACTION_NAME[r.hanh_dong]}</b></span>
            <span className="lv-cell-text"><span className="lv-cell-label">Tài khoản</span><span className="lv-cell-title">{r.nguoi_bi_tac_dong}</span><span className="lv-cell-sub">{r.email_bi_tac_dong}</span></span>
            <span><span className="lv-cell-label">Cũ → mới</span>{logText(r)}</span>
            <span className="lv-cell-text"><span className="lv-cell-label">Người thao tác</span><span>{r.nguoi_thao_tac}</span><span className="lv-cell-sub">{r.ly_do || "Không ghi lý do"}</span></span>
          </div>
        ))}
      </div>
    </section>
  );
}
