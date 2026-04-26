import { GamePlaceholderPanel } from "../../../components/GamePlaceholderPanel";
import { GamePageShell } from "../../../layout/GamePageShell";

export function StoryPage() {
  return (
    <GamePageShell
      eyebrow="Story Space"
      title="Read a Story"
      description="A placeholder page for guided reading, narration, comprehension questions, and story-led interactions."
      modes={["Text", "Audio", "Mixed"]}
      aside={
        <div className="info-card">
          <h3>Planned features</h3>
          <ul className="feature-list">
            <li>Read-along narration</li>
            <li>Tap-to-hear sections again</li>
            <li>Story questions after each chapter</li>
          </ul>
        </div>
      }
    >
      <GamePlaceholderPanel
        title="Read a Story Starter Layout"
        summary="This page is ready for a reading experience with story text, narration controls, and follow-up activities layered into the same shell."
        checklist={[
          "Space for story content and chapters",
          "Room for audio playback controls",
          "Simple return path back to the main hub",
        ]}
      />
    </GamePageShell>
  );
}
