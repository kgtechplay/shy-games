import { ScreenFrame } from "../../../components/layout/ScreenFrame";
import { LoginForm } from "../components/LoginForm";

export function LoginPage() {
  return (
    <main className="page page--hero">
      <section className="hero-card">
        <div className="hero-banner">
          <img className="hero-banner__image" src="/assets/Shy_Banner_New.png" alt="Shy Games banner" />
        </div>
        <ScreenFrame
          eyebrow="Welcome"
          title="Shy Games"
          subtitle="A playful learning space with games, stories, quizzes, and brainy challenges."
        >
          <div className="hero-grid">
            <div className="hero-copy" />
            <LoginForm />
          </div>
        </ScreenFrame>
      </section>
    </main>
  );
}
