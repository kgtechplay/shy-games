import { Link } from "react-router-dom";
import { ScreenFrame } from "../../../components/layout/ScreenFrame";

export function LegalPage({ eyebrow, title, subtitle, children }) {
  return (
    <main className="page page--hero">
      <section className="hero-card">
        <div className="hero-banner">
          <img className="hero-banner__image" src="/assets/Shy_Banner_New.png" alt="Shy Games banner" />
        </div>
        <ScreenFrame eyebrow={eyebrow} title={title} subtitle={subtitle}>
          <article className="legal-page">{children}</article>
        </ScreenFrame>
      </section>
    </main>
  );
}

export function PolicyLinks() {
  return (
    <div className="auth-links">
      <Link className="auth-link" to="/privacy">
        Privacy policy
      </Link>
      <Link className="auth-link" to="/terms">
        Terms
      </Link>
      <Link className="auth-link" to="/delete-account">
        Delete account
      </Link>
      <Link className="auth-link" to="/child-policy">
        Child policy
      </Link>
    </div>
  );
}
