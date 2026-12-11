import { Link } from "react-router-dom";

import xiangFace from "../../assets/images/xiang/home/xiang_face.webp";
import "./siteShell.css";

export default function Footer() {
  return (
    <footer className="xs foot">
      <div className="wrap">
        <div className="foot-grid">
          <div>
            <Link className="brand" to="/">
              <span className="face"><img src={xiangFace} alt="" /></span>
              <span>Xiang<b>lingo</b></span>
            </Link>
            <p className="foot-desc">Nền tảng học và luyện thi tiếng Trung HSK dành cho người Việt.</p>
          </div>
          <div>
            <h4>Hệ thống học tập</h4>
            <ul>
              <li><span>Đánh giá năng lực đầu vào</span></li>
              <li><span>Từ vựng · Nghe · Đọc · Viết</span></li>
              <li><span>Thi thử &amp; Trợ giảng AI Xiang</span></li>
            </ul>
          </div>
          <div>
            <h4>Tài khoản</h4>
            <ul>
              <li><Link to="/dang-nhap">Đăng nhập</Link></li>
              <li><Link to="/dang-ky">Đăng ký học viên</Link></li>
            </ul>
          </div>
        </div>
        <div className="foot-note">
          <span>Xianglingo — Hệ thống hỗ trợ học và luyện thi tiếng Trung HSK.</span>
          <span>Lộ trình học tập cá nhân hóa cùng AI</span>
        </div>
      </div>
    </footer>
  );
}
