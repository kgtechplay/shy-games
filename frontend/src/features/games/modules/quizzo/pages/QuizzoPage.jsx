import { GamePlaceholderPanel } from "../../../components/GamePlaceholderPanel";
import { GamePageShell } from "../../../layout/GamePageShell";

export function QuizzoPage() {
  return (
    <GamePageShell
      eyebrow="Quiz Game"
      title="Quizzo"
      description="An LLM-powered quiz space for topic-based questions, audio prompts, and player answers."
      modes={["Text", "Audio", "Mixed"]}
      aside={
        <div className="info-card">
          <h3>Planned building blocks</h3>
          <ul className="feature-list">
            <li>Topic picker and difficulty selector</li>
            <li>Question flow generated from backend prompts</li>
            <li>Spoken question and spoken answer support</li>
          </ul>
        </div>
      }
    >
      <GamePlaceholderPanel
        title="Quizzo Starter Layout"
        summary="This page is already shaped for a future quiz engine, with room for questions, options, audio controls, scoring, and explanations."
        checklist={[
          "Close button back to the hub",
          "Mode display for text and audio paths",
          "Responsive content and aside layout",
        ]}
      />
    </GamePageShell>
  );
}
