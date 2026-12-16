import { ScreenFrame } from "../../../components/layout/ScreenFrame";

/** Shared banner + frame used by the public sign-in, sign-up and forgot-password pages. */
export function AuthShell({ eyebrow, title, subtitle, children }) {
  return (
    <main className="page page--hero">
      <section className="hero-card">
        <div className="hero-banner">
          <img className="hero-banner__image" src="/assets/Shy_Banner_New.png" alt="Shy Games banner" />
        </div>
        <ScreenFrame eyebrow={eyebrow} title={title} subtitle={subtitle}>
          <div className="hero-grid">
            <div className="hero-copy" />
            {children}
          </div>
        </ScreenFrame>
      </section>
    </main>
  );
}
