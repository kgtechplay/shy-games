import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { PrimaryButton } from "../../../components/common/PrimaryButton";
import { useAuth } from "../../../app/AuthContext";
import { login } from "../../../services/auth";
import { PolicyLinks } from "../../legal/components/LegalPage";

export function LoginForm() {
  const navigate = useNavigate();
  const { login: saveSession } = useAuth();
  const [loginId, setLoginId] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setIsSubmitting(true);

    try {
      const session = await login({ loginId, password });
      saveSession({
        accessToken: session.access_token,
        user: session.user,
      });
      navigate(session.user?.role === "admin" ? "/admin" : "/hub");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form className="login-form" onSubmit={handleSubmit}>
      <label className="field">
        <span className="field__label">Username</span>
        <input
          className="field__input"
          value={loginId}
          onChange={(event) => setLoginId(event.target.value)}
          placeholder="Enter your username"
          autoComplete="username"
        />
      </label>

      <label className="field">
        <span className="field__label">Password</span>
        <input
          className="field__input"
          type="password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          placeholder="Enter your password"
          autoComplete="current-password"
        />
      </label>

      <div className="login-form__hint">
        New here? Create an account and an admin will approve it. You will get an email when it is ready.
      </div>

      {error ? <div className="login-form__error">{error}</div> : null}

      <PrimaryButton type="submit" disabled={isSubmitting}>
        {isSubmitting ? "Signing In..." : "Enter Shy Games"}
      </PrimaryButton>

      <div className="auth-links">
        <Link className="auth-link" to="/signup">
          Create an account
        </Link>
        <Link className="auth-link" to="/forgot-password">
          Forgot password?
        </Link>
        <PolicyLinks />
      </div>
    </form>
  );
}
