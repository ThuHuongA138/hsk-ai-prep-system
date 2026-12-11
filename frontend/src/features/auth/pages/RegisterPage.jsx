import { googleLogin } from "../api/googleLogin.js";
import GoogleSignInButton from "../components/GoogleSignInButton.jsx";
import GoogleLinkForm from "../components/GoogleLinkForm.jsx";
import { useRef, useState } from "react";

import { register } from "../api/register.js";
import AuthField from "../components/AuthField.jsx";
import AuthShell from "../components/AuthShell.jsx";
import ResendVerificationButton from "../components/ResendVerificationButton.jsx";
import { suggestEmail } from "../utils/emailTypo.js";
import { PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH, validatePassword } from "../utils/passwordPolicy.js";

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const FIELD_ORDER = ["hoTen", "email", "password", "confirmPassword"];

const RULES = [
  { key: "len", label: `${PASSWORD_MIN_LENGTH}–${PASSWORD_MAX_LENGTH} ký tự`, test: (p) => p.length >= PASSWORD_MIN_LENGTH && p.length <= PASSWORD_MAX_LENGTH },
  { key: "letter", label: "Có chữ cái", test: (p) => /\p{L}/u.test(p) },
  { key: "digit", label: "Có chữ số", test: (p) => /\d/.test(p) },
];

function validate({ hoTen, email, password, confirmPassword }) {
  const errors = {};
  const name = hoTen.trim();
  const mail = email.trim();
  if (!name) errors.hoTen = "Nhập họ và tên.";
  else if (name.length > 100) errors.hoTen = "Họ tên tối đa 100 ký tự.";
  if (!mail) errors.email = "Nhập email.";
  else if (!EMAIL_PATTERN.test(mail)) errors.email = "Email chưa đúng định dạng, ví dụ: ban@example.com.";
  if (!password) errors.password = "Tạo mật khẩu.";
  else {
    const passwordError = validatePassword(password);
    if (passwordError) errors.password = `${passwordError}.`;
  }
  if (!confirmPassword) errors.confirmPassword = "Nhập lại mật khẩu.";
  else if (confirmPassword !== password) errors.confirmPassword = "Hai mật khẩu chưa giống nhau.";
  return errors;
}

export default function RegisterPage({
  onGoLogin,
  onLogin,
  onGoForgotPassword,
}) {
  const [values, setValues] = useState({ hoTen: "", email: "", password: "", confirmPassword: "" });
  const [fieldErrors, setFieldErrors] = useState({});
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [mood, setMood] = useState("");
  const [tilt, setTilt] = useState(0);
  const [pendingGoogleCredential, setPendingGoogleCredential] = useState("");
  const [emailHintSkipped, setEmailHintSkipped] = useState("");
  const [registered, setRegistered] = useState(null);

  const submittingRef = useRef(false);
  const refs = { hoTen: useRef(null), email: useRef(null), password: useRef(null), confirmPassword: useRef(null) };

  function showMood(next) {
    setMood("");
    requestAnimationFrame(() => setMood(next));
  }

  function bind(name) {
    return {
      value: values[name],
      inputRef: refs[name],
      error: fieldErrors[name],
      disabled: submitting,
      onChange: (e) => {
        const v = e.target.value;
        setValues((s) => ({ ...s, [name]: v }));
        if (name === "hoTen" || name === "email") setTilt(-6 + Math.min(v.length, 28) * 0.5);
        if (fieldErrors[name]) setFieldErrors((f) => ({ ...f, [name]: "" }));
      },
      onBlur: () => { setTilt(0); if (name === "password" || name === "confirmPassword") setMood(""); },
      onFocus: name === "password" || name === "confirmPassword" ? () => setMood("shy") : undefined,
    };
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (submittingRef.current) return;

    const errors = validate(values);
    setFieldErrors(errors);
    const firstBad = FIELD_ORDER.find((k) => errors[k]);
    if (firstBad) {
      refs[firstBad].current?.focus();
      showMood("sad");
      return;
    }

    // Nghi gõ nhầm tên miền: dừng lần đầu để người dùng xem gợi ý; bấm lại là giữ nguyên
    const typed = values.email.trim();
    if (suggestEmail(typed) && emailHintSkipped !== typed) {
      setEmailHintSkipped(typed);
      refs.email.current?.focus();
      return;
    }

    submittingRef.current = true;
    setSubmitting(true);
    setError("");
    try {
      const mail = values.email.trim();
      const data = await register(values.hoTen.trim(), mail, values.password);
      setValues((s) => ({ ...s, password: "", confirmPassword: "" }));
      showMood("happy");
      setRegistered({
        email: data?.email || mail,
        message: data?.message || `Đăng ký thành công. Vui lòng kiểm tra hộp thư ${mail} để xác minh email trước khi đăng nhập.`,
      });
    } catch (err) {
      setError(err?.message || "Đăng ký thất bại, vui lòng thử lại");
      showMood("sad");
    } finally {
      submittingRef.current = false;
      setSubmitting(false);
    }
  }

  async function handleGoogleCredential(credential) {
  if (submittingRef.current || !credential) return;

  submittingRef.current = true;
  setSubmitting(true);
  setError("");

  try {
    const data = await googleLogin(credential);
    onLogin(data);
  } catch (err) {
    if (err?.code === "CAN_LIEN_KET_TAI_KHOAN") {
      setPendingGoogleCredential(credential);
    } else {
      setError(err?.message || "Không thể tiếp tục với Google.");
      showMood("sad");
    }
  } finally {
    submittingRef.current = false;
    setSubmitting(false);
  }
}

if (pendingGoogleCredential) {
  return (
    <AuthShell mode="reg">
      <div className="xa-legacy">
        <GoogleLinkForm
          credential={pendingGoogleCredential}
          onLinked={onLogin}
          onGoForgotPassword={onGoForgotPassword}
          onCancel={(message) => {
            setPendingGoogleCredential("");
            setError(message || "");
          }}
        />
      </div>
    </AuthShell>
  );
}
if (registered) {
  return (
    <AuthShell mode="reg" mood={mood}>
      <section aria-labelledby="reg-verify-title">
        <h1 id="reg-verify-title">Xác minh email</h1>
        <p className="lead">Mở liên kết xác minh trong hộp thư rồi đăng nhập để vào học.</p>
        <div className="alert ok" role="status">
          <svg className="ico" aria-hidden="true"><use href="#i-mail" /></svg>
          <div>{registered.message}</div>
        </div>
        <div className="verify-actions">
          <button className="btn coral block" type="button" onClick={onGoLogin}>
            Đến trang đăng nhập
          </button>
          <ResendVerificationButton email={registered.email} className="xa-resend" />
          <p className="ac-alt">
            Nhập nhầm địa chỉ?{" "}
            <button type="button" className="link" onClick={() => setRegistered(null)}>
              Đăng ký bằng email khác
            </button>
          </p>
        </div>
      </section>
    </AuthShell>
  );
}
  return (
    <AuthShell mode="reg" mood={mood} tilt={tilt}>
      <section aria-labelledby="reg-title">
        <h1 id="reg-title">Tạo tài khoản</h1>
        <p className="lead">Miễn phí. Tài khoản mới là tài khoản Học viên.</p>

        {error && (
          <div className="alert bad" role="alert">
            <svg className="ico" aria-hidden="true"><use href="#i-alert" /></svg>
            <div>{error}</div>
          </div>
        )}
        <div className="gwrap">
          <GoogleSignInButton
            onCredential={handleGoogleCredential}
            disabled={submitting}
          />
        </div>

        <div className="or">HOẶC DÙNG EMAIL</div>
        <form onSubmit={handleSubmit} noValidate>
          <AuthField id="register-name" label="Họ và tên" icon="i-id" autoComplete="name" placeholder="Nguyễn Văn A" maxLength={100} {...bind("hoTen")} />
          <AuthField id="register-email" label="Email" icon="i-mail" type="email" inputMode="email" autoComplete="email" placeholder="ban@example.com" maxLength={255} {...bind("email")}>
            {suggestEmail(values.email.trim()) && (
              <p className="email-hint" role="status">
                Có phải bạn muốn nhập <strong>{suggestEmail(values.email.trim())}</strong>?{" "}
                <button
                  type="button"
                  className="link"
                  onClick={() => setValues((v) => ({ ...v, email: suggestEmail(v.email.trim()) }))}
                >
                  Sửa
                </button>
              </p>
            )}
          </AuthField>
          <AuthField id="register-password" label="Mật khẩu" icon="i-key" password autoComplete="new-password" placeholder={`Ít nhất ${PASSWORD_MIN_LENGTH} ký tự`} maxLength={PASSWORD_MAX_LENGTH} describedBy="register-rules" {...bind("password")}>
            <ul className="rules" id="register-rules">
              {RULES.map((r) => (
                <li key={r.key} className={r.test(values.password) ? "ok" : undefined}>
                  <svg className="ico" aria-hidden="true"><use href="#i-check" /></svg>{r.label}
                </li>
              ))}
            </ul>
          </AuthField>
          <AuthField id="register-confirm-password" label="Nhập lại mật khẩu" icon="i-key" type="password" autoComplete="new-password" placeholder="Nhập lại mật khẩu" maxLength={PASSWORD_MAX_LENGTH} {...bind("confirmPassword")} />
          <button className="btn coral block" type="submit" disabled={submitting}>
            {submitting ? (<><span className="spinner" aria-hidden="true"></span>Đang tạo tài khoản…</>) : "Tạo tài khoản"}
          </button>
        </form>
      </section>
    </AuthShell>
  );
}
