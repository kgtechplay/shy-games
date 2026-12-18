import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { PrimaryButton } from "../../../components/common/PrimaryButton";
import { deleteAccount, fetchSupportContact } from "../../../services/auth";
import { LegalPage } from "../components/LegalPage";

export function DeleteAccountPage() {
  const [loginId, setLoginId] = useState("");
  const [password, setPassword] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [supportEmail, setSupportEmail] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    fetchSupportContact()
      .then((result) => setSupportEmail(result.support_email || ""))
      .catch(() => setSupportEmail(""));
  }, []);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setNotice("");
    if (!confirmed) {
      setError("Confirm that you want this account deleted.");
      return;
    }
    setIsSubmitting(true);
    try {
      const result = await deleteAccount({ loginId: loginId.trim(), password });
      setNotice(result.message);
      setLoginId("");
      setPassword("");
      setConfirmed(false);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <LegalPage
      eyebrow="Play Store"
      title="Delete your account"
      subtitle="You can delete a Shy Games account from this page. You do not need the app installed."
    >
      <h2>What is deleted</h2>
      <ul>
        <li>Username and display name</li>
        <li>Email address</li>
        <li>Password</li>
        <li>Sign-in sessions for that account</li>
      </ul>
      <p>
        Deletion happens as soon as the username and password are confirmed. We do not keep a separate copy of
        the profile. Admin accounts cannot be removed from this page.
      </p>

      <h2>Request deletion</h2>
      <form className="login-form legal-form" onSubmit={handleSubmit}>
        <label className="field">
          <span className="field__label">Username</span>
          <input
            className="field__input"
            value={loginId}
            onChange={(event) => setLoginId(event.target.value)}
            autoComplete="username"
            required
          />
        </label>
        <label className="field">
          <span className="field__label">Password</span>
          <input
            className="field__input"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="current-password"
            required
          />
        </label>
        <label className="legal-check">
          <input
            type="checkbox"
            checked={confirmed}
            onChange={(event) => setConfirmed(event.target.checked)}
          />
          <span>I understand this permanently deletes the account.</span>
        </label>
        {notice ? (
          <div className="login-form__success" role="status">
            {notice}
          </div>
        ) : null}
        {error ? <div className="login-form__error">{error}</div> : null}
        <PrimaryButton type="submit" disabled={isSubmitting}>
          {isSubmitting ? "Deleting..." : "Delete Account"}
        </PrimaryButton>
      </form>

      <h2>If you cannot sign in</h2>
      <p>
        A parent or guardian can email
        {supportEmail ? (
          <>
            {" "}
            <a className="auth-link" href={`mailto:${supportEmail}`}>
              {supportEmail}
            </a>
          </>
        ) : (
          " the Shy Games admin"
        )}{" "}
        with the player’s username and ask for the account to be deleted. See the{" "}
        <Link className="auth-link" to="/child-policy">
          child safety and privacy policy
        </Link>{" "}
        for the information we hold.
      </p>
      <p>
        <Link className="auth-link" to="/">
          Back to sign in
        </Link>
      </p>
    </LegalPage>
  );
}
