import { Link } from "react-router-dom";

import xiangFace from "../../assets/images/xiang/home/xiang_face.webp";
import { useAuth } from "../../features/auth/context/AuthContext.jsx";
import DictionaryButton from "../../features/search/components/DictionaryButton.jsx";
import { homePathForRole } from "../../features/auth/utils/roles.js";
import "./siteShell.css";

export default function Header() {
  const { user, logout } = useAuth();
  const home = user ? homePathForRole(user.vai_tro) : null;

  return (
    <header className="xs site-head">
      <div className="wrap">
        <Link className="brand" to="/" aria-label="Xianglingo – Trang chủ">
          <span className="face"><img src={xiangFace} alt="" /></span>
          <span>Xiang<b>lingo</b></span>
        </Link>
        <div className="head-actions">
          <DictionaryButton />
          {user ? (
            home && (
              <span className="ha-user">
                <button type="button" className="gline" onClick={logout}>Đăng xuất</button>
                <Link className="btn sm" to={home}>Vào trang của tôi</Link>
              </span>
            )
          ) : (
            <span className="ha-user">
              <Link className="gline" to="/dang-nhap">Đăng nhập</Link>
              <Link className="btn sm" to="/dang-ky">Đăng ký</Link>
            </span>
          )}
        </div>
      </div>
    </header>
  );
}
