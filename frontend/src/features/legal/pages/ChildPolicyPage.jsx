import { Link } from "react-router-dom";
import { LegalPage } from "../components/LegalPage";

export function ChildPolicyPage() {
  return (
    <LegalPage
      eyebrow="Play Store"
      title="Child safety and privacy"
      subtitle="Shy Games is a learning app for children and teens aged 12 to 16. This page explains how we treat their information and how a parent or guardian can reach us."
    >
      <p>Last updated 17 December 2026.</p>

      <h2>Who the app is for</h2>
      <p>
        Shy Games offers quizzes, puzzles, stories, and other learning games for players aged 12 to 16. A new
        account is reviewed by an admin before the player can sign in.
      </p>

      <h2>Information we collect</h2>
      <ul>
        <li>Username, display name, and email address</li>
        <li>Password, stored only as a hash</li>
        <li>Age band, so the experience stays aimed at 12 to 16 year olds</li>
        <li>Sign-in sessions and the play needed to run a game, such as a score in the current round</li>
      </ul>
      <p>
        We use this information to create the account, let the player sign in, and run the games. We do not sell
        personal information. The app does not show third-party ads.
      </p>

      <h2>How games are written</h2>
      <p>
        Some games create questions or stories with an AI model. Those requests include the topic the player
        chose, not the player’s email address or password. The instructions for those games require
        age-appropriate, non-violent, and non-sexual content.
      </p>

      <h2>Parents and guardians</h2>
      <p>
        A parent or guardian can ask what information we hold for a player, ask us to correct it, or ask us to
        delete the account. Deletion is available on the{" "}
        <Link className="auth-link" to="/delete-account">
          Delete account
        </Link>{" "}
        page without installing the app. If you cannot sign in, use the contact address on that page and include
        the player’s username.
      </p>

      <h2>How long we keep information</h2>
      <p>
        Account details stay until the account is deleted. When an account is deleted, the username, display
        name, email, password, and sign-in sessions are removed from the active database at that time. We do not
        keep a separate profile after that.
      </p>

      <p>
        <Link className="auth-link" to="/">
          Back to sign in
        </Link>
      </p>
    </LegalPage>
  );
}
