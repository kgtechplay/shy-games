import { Link } from "react-router-dom";
import { LegalPage } from "../components/LegalPage";

export function TermsPage() {
  return (
    <LegalPage
      eyebrow="Legal"
      title="Terms of use"
      subtitle="The simple rules for using Shy Games."
    >
      <p>Last updated 17 December 2026.</p>

      <h2>Using the app</h2>
      <p>
        Shy Games is for players aged 12 to 16. If you are under 18, please make sure a parent or guardian knows
        you are using it. By creating an account or signing in you agree to these terms.
      </p>

      <h2>Your account</h2>
      <ul>
        <li>Accounts are approved by an admin. We can decline or remove an account.</li>
        <li>Keep your password private and do not share your account.</li>
        <li>Give an email address that you or a parent or guardian can read.</li>
      </ul>

      <h2>Play fair and be kind</h2>
      <ul>
        <li>Do not type anything harmful, hateful, sexual, or personal about other people.</li>
        <li>Do not try to break, overload, or get into parts of the app that are not meant for you.</li>
        <li>Do not use the app to cheat other players or to collect information about them.</li>
      </ul>

      <h2>AI-written content</h2>
      <p>
        Some questions, stories, and feedback are written by an AI model. We ask it to keep content suitable for
        teens, but it can make mistakes. Please check important facts with a teacher or a trusted source.
      </p>

      <h2>Availability</h2>
      <p>
        We try to keep the app running but it is provided “as is”. Games and features may change, pause, or be
        removed, and we cannot promise it will always be available or free of errors.
      </p>

      <h2>Ending your account</h2>
      <p>
        You can stop using the app at any time and delete your account on the{" "}
        <Link className="auth-link" to="/delete-account">
          delete account
        </Link>{" "}
        page. We can end access for anyone who breaks these terms.
      </p>

      <h2>More information</h2>
      <p>
        Read how we handle information in the{" "}
        <Link className="auth-link" to="/privacy">
          privacy policy
        </Link>
        .
      </p>

      <p>
        <Link className="auth-link" to="/">
          Back to sign in
        </Link>
      </p>
    </LegalPage>
  );
}
