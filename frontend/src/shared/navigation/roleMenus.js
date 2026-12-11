export const STUDENT_MENU = [
  { to: "/hoc-vien", label: "Trang chủ", icon: "home", end: true, tab: true, group: "Học tập" },
  { to: "/hoc-vien/tai-lieu", label: "Tài liệu tra cứu", icon: "doc", tab: true, group: "Học tập" },
  { to: "/hoc-vien/on-luyen", label: "Ôn luyện", icon: "route", tab: true, group: "Học tập" },
  { to: "/hoc-vien/so-tay-cau-sai", label: "Sổ tay câu sai", icon: "book", tab: true, group: "Học tập" },
  { to: "/hoc-vien/thi-thu", label: "Thi thử", icon: "timer", tab: true, group: "Học tập" },
  { to: "/hoc-vien/thong-ke", label: "Lịch sử thi thử & Thống kê", icon: "chart", group: "Theo dõi" },
  { to: "/hoc-vien/ca-nhan", label: "Cá nhân", icon: "user", group: "Theo dõi" },
];

export const LECTURER_MENU = [
  { to: "/giang-vien", label: "Tổng quan", icon: "home", end: true, group: "Không gian làm việc" },
  { to: "/giang-vien/cap-do", label: "Cấp độ", icon: "layers", group: "Danh mục & Tài liệu" },
  { to: "/giang-vien/tu-vung", label: "Từ vựng", icon: "pen", group: "Danh mục & Tài liệu" },
  { to: "/giang-vien/hoc-lieu", label: "Tài liệu tra cứu", icon: "doc", group: "Danh mục & Tài liệu" },
  { to: "/giang-vien/cau-hoi", label: "Ngân hàng câu hỏi", icon: "spark", group: "Đề & Ôn luyện" },
  { to: "/giang-vien/bo-de", label: "Đề thi thử HSK", icon: "timer", group: "Đề & Ôn luyện" },
  { to: "/giang-vien/bai-luyen", label: "Bài ôn luyện", icon: "route", group: "Đề & Ôn luyện" },
  { to: "/giang-vien/cham-viet", label: "Chấm bài Viết", icon: "check", badge: "cham_sai_cho", group: "Kiểm duyệt" },
  { to: "/giang-vien/bao-loi", label: "Báo lỗi nội dung", icon: "alert", badge: "bao_loi_moi", group: "Kiểm duyệt" },
];

export const ADMIN_MENU = [
  { to: "/quan-tri", label: "Tổng quan", icon: "home", end: true, group: "Hệ thống" },
  { to: "/quan-tri/tai-khoan", label: "Tài khoản", icon: "user", group: "Hệ thống" },
  { to: "/quan-tri/vai-tro", label: "Vai trò", icon: "layers", group: "Hệ thống" },
  { to: "/quan-tri/nhat-ky", label: "Nhật ký quản trị", icon: "doc", group: "Hệ thống" },
];
