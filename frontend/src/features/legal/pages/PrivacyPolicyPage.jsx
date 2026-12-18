import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { fetchSupportContact } from "../../../services/auth";
import { LegalPage } from "../components/LegalPage";

export function PrivacyPolicyPage() {
  const [supportEmail, setSupportEmail] = useState("");

  useEffect(() => {
    fetchSupportContact()
      .then((result) => setSupportEmail(result.support_email || ""))
      .catch(() => setSupportEmail(""));
  }, []);

  return (
    <LegalPage
      eyebrow="Legal"
      title="Privacy policy"
      subtitle="What Shy Games collects, why we collect it, who it is shared with, and how to have it deleted."
    >
      <p>Last updated 17 December 2026.</p>

      <p>
        Shy Games (“we”, “us”) is a game hub for players aged 12 to 16. This policy applies to the Shy Games
        Android app and the Shy Games website. Please read it together with the{" "}
        <Link className="auth-link" to="/child-policy">
          child safety and privacy
        </Link>{" "}
        page.
      </p>

      <h2>Information we collect</h2>
      <ul>
        <li>
          <strong>Account details:</strong> username, display name, email address, age band, and a password that
          is stored only as a salted hash.
        </li>
        <li>
          <strong>Sign-in data:</strong> a session token kept on your device so you stay signed in until you sign
          out.
        </li>
        <li>
          <strong>Game activity:</strong> the topics, answers, and scores you enter while playing. Most of this
          exists only for the current round and is not kept afterwards.
        </li>
        <li>
          <strong>Emails we send you:</strong> account approval notices and temporary passwords.
        </li>
      </ul>
      <p>
        We do not collect your location, contacts, photos, microphone, or camera, and the app only asks for
        internet access. We do not use advertising or analytics tools.
      </p>

      <h2>How we use it</h2>
      <ul>
        <li>To create your account, let an admin approve it, and let you sign in</li>
        <li>To run the games, score your answers, and show you results</li>
        <li>To send account emails such as approval and password-reset messages</li>
        <li>To send a Fun@School round summary (player, score, and answers) to the app admin</li>
        <li>To keep the service secure and to reply to requests about your account</li>
      </ul>
      <p>We do not sell personal information and we do not use it for advertising.</p>

      <h2>Who it is shared with</h2>
      <p>We only share information with the services that run the app for us:</p>
      <ul>
        <li>
          <strong>Database hosting (Supabase):</strong> stores account records.
        </li>
        <li>
          <strong>App hosting (Render):</strong> runs the server that the app talks to.
        </li>
        <li>
          <strong>Email delivery (Google Gmail):</strong> sends the emails described above.
        </li>
        <li>
          <strong>AI provider (OpenAI):</strong> some games write questions, stories, or feedback with an AI
          model. Those requests contain game text such as a topic or an answer. They do not include your email
          address or password.
        </li>
      </ul>
      <p>We may also disclose information if the law requires it.</p>

      <h2>Children and teens</h2>
      <p>
        The app is meant for players aged 12 to 16. New accounts are reviewed by an admin before they can be used.
        If you are a parent or guardian and want to see, correct, or delete your child’s information, use the
        contact details below or the delete page.
      </p>

      <h2>How long we keep information</h2>
      <p>
        Account details are kept until the account is deleted. When you delete an account, the username, display
        name, email address, password hash, and sign-in sessions are removed from the active database straight
        away. Emails already delivered stay in the inboxes they were sent to. Our hosting providers may keep
        short-lived technical logs.
      </p>

      <h2>Your choices</h2>
      <ul>
        <li>
          Delete your account at any time on the{" "}
          <Link className="auth-link" to="/delete-account">
            delete account
          </Link>{" "}
          page. You do not need the app installed.
        </li>
        <li>Change your password in the app, or use “Forgot password” to receive a temporary one by email.</li>
        <li>Ask us what we hold about you or to correct it by contacting us below.</li>
      </ul>

      <h2>Security</h2>
      <p>
        Passwords are hashed, traffic between the app and our server is encrypted with HTTPS, and admin tools
        require an admin sign-in. No system is completely secure, so please choose a password you do not use
        anywhere else.
      </p>

      <h2>Changes to this policy</h2>
      <p>
        If we change this policy we will update the date at the top. If a change is significant we will tell
        players in the app.
      </p>

      <h2>Contact us</h2>
      <p>
        Questions about this policy or your information? Email
        {supportEmail ? (
          <>
            {" "}
            <a className="auth-link" href={`mailto:${supportEmail}`}>
              {supportEmail}
            </a>
          </>
        ) : (
          " the Shy Games admin"
        )}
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
