import { useEffect, useRef, useState } from "react";

const SCRIPT_SRC = "https://accounts.google.com/gsi/client";
let scriptPromise = null;
let initializedClientId = null;
let activeCredentialHandler = null;

function loadGoogleScript() {
  if (window.google?.accounts?.id) return Promise.resolve();
  if (!scriptPromise) {
    scriptPromise = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = SCRIPT_SRC;
      script.async = true;
      script.defer = true;
      script.onload = () => resolve();
      script.onerror = () => {
        scriptPromise = null; // Cho phép thử tải lại ở lần sau
        reject(new Error("Không tải được thư viện Google"));
      };
      document.head.appendChild(script);
    });
  }
  return scriptPromise;
}

export default function GoogleSignInButton({ onCredential, disabled = false }) {
  const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID;
  const containerRef = useRef(null);
  const callbackRef = useRef(onCredential);
  const [loadError, setLoadError] = useState("");

  callbackRef.current = onCredential;

  useEffect(() => {
    if (!clientId) return undefined;
    let cancelled = false;

    loadGoogleScript()
      .then(() => {
        if (cancelled || !containerRef.current) return;
        activeCredentialHandler = (response) => callbackRef.current?.(response.credential);
        if (initializedClientId !== clientId) {
          window.google.accounts.id.initialize({
            client_id: clientId,
            ux_mode: "popup",
            callback: (response) => activeCredentialHandler?.(response),
          });
          initializedClientId = clientId;
        }
        const maxViewport = typeof window !== "undefined" ? Math.max(200, window.innerWidth - 72) : 400;
        const measured = containerRef.current.offsetWidth || maxViewport;
        const width = Math.max(200, Math.min(400, maxViewport, Math.round(measured)));
        containerRef.current.innerHTML = "";
        window.google.accounts.id.renderButton(containerRef.current, {
          type: "standard",
          theme: "outline",
          size: "large",
          text: "continue_with",
          shape: "pill",
          logo_alignment: "left",
          locale: "vi",
          width,
        });
      })
      .catch(() => {
        if (!cancelled) setLoadError("Không tải được Đăng nhập Google. Hãy kiểm tra kết nối mạng.");
      });

    return () => {
      cancelled = true;
    };
  }, [clientId]);

  if (!clientId) return <p role="alert">Chưa cấu hình VITE_GOOGLE_CLIENT_ID.</p>;
  if (loadError) return <p role="alert">{loadError}</p>;

  return (
    <div
      className="gbtn-slot"
      ref={containerRef}
      aria-disabled={disabled}
      style={disabled ? { pointerEvents: "none", opacity: 0.6 } : undefined}
    />
  );
}