import { useState } from "react";
import { Link } from "react-router-dom";
import { PrimaryButton } from "../../../components/common/PrimaryButton";
import { requestPasswordReset } from "../../../services/auth";
import { AuthShell } from "../components/AuthShell";

export function ForgotPasswordPage() {
  const [identifier, setIdentifier] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setNotice("");
    setIsSubmitting(true);

    try {
      const result = await requestPasswordReset(identifier.trim());
      setNotice(result.message);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <AuthShell
      eyebrow="Account help"
      title="Forgot your password?"
      subtitle="Enter your username or email. We will email you a new temporary password."
    >
      <form className="login-form" onSubmit={handleSubmit}>
        <label className="field">
          <span className="field__label">Username or email</span>
          <input
            className="field__input"
            value={identifier}
            onChange={(event) => setIdentifier(event.target.value)}
            placeholder="Your username or the email you signed up with"
            autoComplete="username"
            minLength={3}
            required
          />
        </label>

        {notice ? (
          <div className="login-form__success" role="status">
            <strong>Check your inbox.</strong> {notice}
          </div>
        ) : null}
        {error ? <div className="login-form__error">{error}</div> : null}

        <PrimaryButton type="submit" disabled={isSubmitting}>
          {isSubmitting ? "Sending..." : "Email Me a New Password"}
        </PrimaryButton>

        <div className="auth-links">
          <Link className="auth-link" to="/">
            Back to sign in
          </Link>
        </div>
      </form>
    </AuthShell>
  );
}
