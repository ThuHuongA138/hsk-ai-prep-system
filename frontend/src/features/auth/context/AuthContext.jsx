import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import { http, LOGOUT_REASON_KEY, SESSION_EXPIRED_EVENT } from "../../../shared/api/httpClient.js";

const AuthContext = createContext(null);
// Giữ đăng nhập khi tải lại trang; đóng tab thì mất (sessionStorage). Chỉ lưu token, không lưu thông tin khác.
const TOKEN_KEY = "xianglingo-token";

function readToken() {
  try {
    return sessionStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

function writeToken(value) {
  try {
    if (value) sessionStorage.setItem(TOKEN_KEY, value);
    else sessionStorage.removeItem(TOKEN_KEY);
  } catch {
    // trình duyệt chặn lưu trữ: vẫn đăng nhập được, chỉ mất khi tải lại
  }
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(readToken);
  const [user, setUser] = useState(null);
  // có token đã lưu → hỏi lại máy chủ xem còn hợp lệ không trước khi cho vào trang cần đăng nhập
  const [checking, setChecking] = useState(() => Boolean(readToken()));
  const [restoreErr, setRestoreErr] = useState("");
  const [restoreTick, setRestoreTick] = useState(0);

  useEffect(() => {
    const saved = readToken();
    if (!saved) return undefined;
    const controller = new AbortController();
    setChecking(true);
    setRestoreErr("");
    http.get("/api/auth/me", { token: saved, signal: controller.signal })
      .then((me) => {
        if (!controller.signal.aborted) setUser(me);
      })
      .catch((error) => {
        if (controller.signal.aborted || error?.name === "AbortError") return;
        if (error?.status === 401 || error?.status === 403) {
          writeToken(null);
          setToken(null);
        } else {
          setRestoreErr(error?.message || "Không kết nối được máy chủ");
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setChecking(false);
      });
    return () => controller.abort();
  }, [restoreTick]);

  const login = useCallback((data) => {
    if (!data?.access_token || !data?.user) {
      throw new Error("Phản hồi đăng nhập không hợp lệ");
    }
    writeToken(data.access_token);
    setToken(data.access_token);
    setUser(data.user);
    setChecking(false);
  }, []);

  // Gọi sau khi xác minh email thành công để ẩn thanh nhắc
  const markEmailVerified = useCallback(() => {
    setUser((current) => (current ? { ...current, email_da_xac_minh: true } : current));
  }, []);

  const logout = useCallback(() => {
    writeToken(null);
    setToken(null);
    setUser(null);
  }, []);

  // Máy chủ trả 401 cho token đang dùng (bị thu hồi hoặc hết hạn) -> đăng xuất để RequireRole đưa về trang Đăng nhập
  useEffect(() => {
    const onExpired = (event) => {
      const detail = event?.detail?.message;
      const reason = typeof detail === "string" && !detail.startsWith("Chưa đăng nhập")
        ? detail
        : "Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại.";
      try {
        sessionStorage.setItem(LOGOUT_REASON_KEY, reason);
      } catch {
        /* bỏ qua */
      }
      logout();
    };
    window.addEventListener(SESSION_EXPIRED_EVENT, onExpired);
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, onExpired);
  }, [logout]);

  const value = useMemo(
    () => ({ token, user, checking, isAuthenticated: Boolean(token && user), login, logout, markEmailVerified }),
    [token, user, checking, login, logout, markEmailVerified]
  );

  // Đang khôi phục đăng nhập: chưa vẽ trang để không bị đẩy về trang đăng nhập hay hiện giao diện Khách
  return (
    <AuthContext.Provider value={value}>
      {checking ? (
        <p className="auth-restoring" role="status">Đang tải…</p>
      ) : restoreErr && token && !user ? (
        <div className="auth-restoring" role="alert">
          <p>{restoreErr}</p>
          <button type="button" onClick={() => setRestoreTick((t) => t + 1)}>Thử kết nối lại</button>
        </div>
      ) : (
        children
      )}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === null) {
    throw new Error("useAuth phải được dùng bên trong AuthProvider");
  }
  return context;
}
