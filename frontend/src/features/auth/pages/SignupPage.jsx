import { useState } from "react";
import { Link } from "react-router-dom";
import { PrimaryButton } from "../../../components/common/PrimaryButton";
import { signup } from "../../../services/auth";
import { AuthShell } from "../components/AuthShell";
import { PolicyLinks } from "../../legal/components/LegalPage";

export function SignupPage() {
  const [form, setForm] = useState({ loginId: "", email: "", password: "", confirmPassword: "" });
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  function updateField(name) {
    return (event) => setForm((current) => ({ ...current, [name]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    if (form.password !== form.confirmPassword) {
      setError("The two passwords do not match.");
      return;
    }

    setIsSubmitting(true);
    try {
      const result = await signup({
        loginId: form.loginId.trim(),
        email: form.email.trim(),
        password: form.password,
      });
      setSuccessMessage(result.message);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <AuthShell
      eyebrow="Join us"
      title="Create your account"
      subtitle="Sign up with a username and your email. An admin will approve your account before you can play."
    >
      {successMessage ? (
        <div className="login-form">
          <div className="login-form__success">{successMessage}</div>
          <Link className="auth-link" to="/">
            Back to sign in
          </Link>
        </div>
      ) : (
        <form className="login-form" onSubmit={handleSubmit}>
          <label className="field">
            <span className="field__label">Username</span>
            <input
              className="field__input"
              value={form.loginId}
              onChange={updateField("loginId")}
              placeholder="Pick a unique username"
              autoComplete="username"
              minLength={3}
              maxLength={40}
              pattern="[A-Za-z0-9_.\-]+"
              title="Letters, numbers, dot, dash, and underscore only."
              required
            />
          </label>

          <label className="field">
            <span className="field__label">Email</span>
            <input
              className="field__input"
              type="email"
              value={form.email}
              onChange={updateField("email")}
              placeholder="you@example.com"
              autoComplete="email"
              required
            />
          </label>

          <label className="field">
            <span className="field__label">Password</span>
            <input
              className="field__input"
              type="password"
              value={form.password}
              onChange={updateField("password")}
              placeholder="At least 6 characters"
              autoComplete="new-password"
              minLength={6}
              required
            />
          </label>

          <label className="field">
            <span className="field__label">Confirm password</span>
            <input
              className="field__input"
              type="password"
              value={form.confirmPassword}
              onChange={updateField("confirmPassword")}
              placeholder="Type the password again"
              autoComplete="new-password"
              required
            />
          </label>

          {error ? <div className="login-form__error">{error}</div> : null}

          <PrimaryButton type="submit" disabled={isSubmitting}>
            {isSubmitting ? "Submitting..." : "Request Account"}
          </PrimaryButton>

          <div className="auth-links">
            <span>Already approved?</span>
            <Link className="auth-link" to="/">
              Sign in
            </Link>
            <PolicyLinks />
          </div>
        </form>
      )}
    </AuthShell>
  );
}
