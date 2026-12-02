import { Fragment, useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";

import xiangFace from "../assets/images/xiang/home/xiang_face.webp";
import VerifyEmailBanner from "../features/auth/components/VerifyEmailBanner.jsx";
import { useAuth } from "../features/auth/context/AuthContext.jsx";
import Icon from "../shared/components/Icon.jsx";
import BackButton from "../shared/components/BackButton.jsx";
import ScrollNav from "../shared/components/ScrollNav.jsx";
import { useTheme } from "../shared/hooks/useTheme.js";
import "./staffShell.css";

// Khung trang theo bản mô phỏng: thanh bên + thanh trên. tabs = điện thoại dùng thanh tab ở đáy (Học viên)
export default function StaffLayout({ roleLabel, menu, badges = {}, tabs = false, variant = "", topExtra = null, floating = null }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [theme] = useTheme();
  const [navOpen, setNavOpen] = useState(false);

  useEffect(() => setNavOpen(false), [location.pathname]);

  function handleLogout() {
    logout();
    navigate("/dang-nhap", { replace: true });
  }

  const current = [...menu]
    .sort((a, b) => b.to.length - a.to.length)
    .find((item) => (item.end ? location.pathname === item.to : location.pathname.startsWith(item.to)));
  const isTopMenu = menu.some((item) => item.to === location.pathname);
  const homePath = menu[0]?.to || "/";
  // Nút mũi tên đi "lên" trang cha trong menu (vd. /hoc-vien/on-luyen/nghe → Lộ trình ôn), không lùi lịch sử,
  // để không quay lại màn kết quả bài vừa làm
  const parentPath = current && current.to !== homePath && current.to !== location.pathname ? current.to : null;
  const initial = (user?.ho_ten || "?").trim().charAt(0).toUpperCase();

  return (
    <div className={`xg${tabs ? " xg--tabs" : ""}${variant ? ` xg--${variant}` : ""}`} data-theme={theme}>
      <aside className={`xg-side${navOpen ? " is-open" : ""}`} aria-label={`Menu ${roleLabel}`}>
        <Link to={homePath} className="xg-brand" aria-label="Xianglingo – Trang chủ">
          <span className="xg-brand__face"><img src={xiangFace} alt="" /></span>
          <span>Xiang<b>lingo</b></span>
        </Link>
        <span className="xg-role">{roleLabel}</span>
        <nav className="xg-nav">
          {menu.map((item, idx) => {
            const showGroup = item.group && (idx === 0 || menu[idx - 1].group !== item.group);
            return (
              <Fragment key={item.to}>
                {showGroup && <span className="xg-nav__label">{item.group}</span>}
                <NavLink to={item.to} end={item.end} className={({ isActive }) => (isActive ? "is-active" : undefined)}>
                  <Icon name={item.icon} />
                  <span>{item.label}</span>
                  {item.badge && badges[item.badge] > 0 && <span className="xg-badge" aria-label={`${badges[item.badge]} việc chờ`}>{badges[item.badge]}</span>}
                </NavLink>
              </Fragment>
            );
          })}
        </nav>
        <div className="xg-side__foot">
          <button type="button" className="xg-logout" onClick={handleLogout}>
            <Icon name="logout" />
            <span>Đăng xuất</span>
          </button>
        </div>
      </aside>
      {navOpen && <button type="button" className="xg-scrim" aria-label="Đóng menu" onClick={() => setNavOpen(false)} />}

      <div className="xg-main">
        <header className="xg-top">
          <div className="xg-top__in">
            <button type="button" className="xg-icon-btn xg-menu-btn" aria-label="Mở menu" aria-expanded={navOpen} onClick={() => setNavOpen(true)}>
              <Icon name="menu" />
            </button>
            {location.pathname !== homePath && (
              <BackButton home={homePath} to={isTopMenu ? homePath : parentPath} className="xg-icon-btn" />
            )}
            <span className="xg-top__title">{current?.label ?? roleLabel}</span>
            <span className="xg-top__spacer" />
            {topExtra}
            <span className="xg-user-chip" title={user?.ho_ten || ""}>
              <span className="xg-top__user">{user?.ho_ten}</span>
              <span className="xg-avatar" aria-hidden="true">{initial}</span>
            </span>
          </div>
        </header>
        <VerifyEmailBanner />
        <main className="xg-content">
          <Outlet />
        </main>
      </div>
      <ScrollNav raised={tabs} />
      {floating}
      {tabs && (
        <nav className="xg-tabs" aria-label={`Menu nhanh ${roleLabel}`}>
          {menu.filter((item) => item.tab).map((item) => (
            <NavLink key={item.to} to={item.to} end={item.end} className={({ isActive }) => (isActive ? "is-active" : undefined)}>
              <Icon name={item.icon} size={22} />
              <span>{item.label}</span>
            </NavLink>
          ))}
          <button type="button" className={menu.some((item) => !item.tab && location.pathname.startsWith(item.to)) ? "is-active" : undefined}
            aria-expanded={navOpen} onClick={() => setNavOpen(true)}>
            <Icon name="menu" size={22} />
            <span>Thêm</span>
          </button>
        </nav>
      )}
    </div>
  );
}
