import { LoginForm } from "../components/LoginForm";
import { AuthShell } from "../components/AuthShell";

export function LoginPage() {
  return (
    <AuthShell
      eyebrow="Welcome"
      title="Shy Games"
      subtitle="A playful learning space with games, stories, quizzes, and brainy challenges."
    >
      <LoginForm />
    </AuthShell>
  );
}
