import { GamePlaceholderPanel } from "../../../components/GamePlaceholderPanel";
import { GamePageShell } from "../../../layout/GamePageShell";

export function RiddlesPage() {
  return (
    <GamePageShell
      eyebrow="Word Play"
      title="Riddles"
      description="A placeholder page for clue-based challenges, spoken riddles, and explain-the-answer style feedback."
      modes={["Text", "Audio"]}
      aside={
        <div className="info-card">
          <h3>Future direction</h3>
          <ul className="feature-list">
            <li>Daily riddle sets</li>
            <li>Voice playback for each clue</li>
            <li>Hint ladder before revealing the answer</li>
          </ul>
        </div>
      }
    >
      <GamePlaceholderPanel
        title="Riddles Starter Layout"
        summary="This page is designed for short question-and-answer loops, which makes it a natural fit for either simple text prompts or audio-led play."
        checklist={[
          "Question area ready for clue display",
          "Simple path for text or spoken answers",
          "Expandable feedback area for hints",
        ]}
      />
    </GamePageShell>
  );
}
