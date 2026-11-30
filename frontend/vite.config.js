import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const BACKEND_URL = "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // Windows: trình soạn thảo / ghi tệp an toàn tạo thư mục tạm cạnh tệp nguồn
    // (.TenFile.jsx.<pid>.<uuid>.tmpdir). Chokidar cố watch chúng và báo EBUSY làm ngập log.
    watch: {
      ignored: ["**/*.tmp", "**/*.tmpdir/**", "**/*.swp", "**/*~"],
    },
    headers: {
      "Cross-Origin-Opener-Policy": "same-origin-allow-popups",
    },
    proxy: {
      "/api": { target: BACKEND_URL, changeOrigin: true },
      "/media": { target: BACKEND_URL, changeOrigin: true },
    },
  },
});