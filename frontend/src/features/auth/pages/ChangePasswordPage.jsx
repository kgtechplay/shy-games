import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ScreenFrame } from "../../../components/layout/ScreenFrame";
import { BrandLogo } from "../../../components/common/BrandLogo";
import { PrimaryButton } from "../../../components/common/PrimaryButton";
import { useAuth } from "../../../app/AuthContext";
import { changePassword } from "../../../services/auth";

const EMPTY_FORM = { currentPassword: "", newPassword: "", confirmPassword: "" };

export function ChangePasswordPage() {
  const navigate = useNavigate();
  const { session, logout } = useAuth();
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const homePath = session.user?.role === "admin" ? "/admin" : "/hub";

  function updateField(name) {
    return (event) => setForm((current) => ({ ...current, [name]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setNotice("");

    if (form.newPassword !== form.confirmPassword) {
      setError("The new passwords do not match.");
      return;
    }

    setIsSubmitting(true);
    try {
      const result = await changePassword(session.accessToken, {
        currentPassword: form.currentPassword,
        newPassword: form.newPassword,
      });
      setNotice(result.message);
      setForm(EMPTY_FORM);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="page">
      <section className="hub-shell">
        <ScreenFrame
          lead={<BrandLogo compact />}
          eyebrow="Account"
          title="Change Password"
          subtitle="Enter your current password, then choose a new one. If you forgot it, log out and use the Forgot password link on the sign-in page."
          actions={
            <>
              <PrimaryButton type="button" variant="ghost" onClick={() => navigate(homePath)}>
                Back
              </PrimaryButton>
              <PrimaryButton type="button" variant="ghost" onClick={logout}>
                Log Out
              </PrimaryButton>
            </>
          }
        >
          <form className="login-form change-password-form" onSubmit={handleSubmit}>
            <label className="field">
              <span className="field__label">Current password</span>
              <input
                className="field__input"
                type="password"
                value={form.currentPassword}
                onChange={updateField("currentPassword")}
                autoComplete="current-password"
                required
              />
            </label>

            <label className="field">
              <span className="field__label">New password</span>
              <input
                className="field__input"
                type="password"
                value={form.newPassword}
                onChange={updateField("newPassword")}
                placeholder="At least 6 characters"
                autoComplete="new-password"
                minLength={6}
                required
              />
            </label>

            <label className="field">
              <span className="field__label">Confirm new password</span>
              <input
                className="field__input"
                type="password"
                value={form.confirmPassword}
                onChange={updateField("confirmPassword")}
                autoComplete="new-password"
                required
              />
            </label>

            {notice ? (
              <div className="login-form__success" role="status">
                {notice}
              </div>
            ) : null}
            {error ? <div className="login-form__error">{error}</div> : null}

            <PrimaryButton type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Saving..." : "Update Password"}
            </PrimaryButton>
          </form>
        </ScreenFrame>
      </section>
    </main>
  );
}
