import { GamePlaceholderPanel } from "../../../components/GamePlaceholderPanel";
import { GamePageShell } from "../../../layout/GamePageShell";

export function PuzzlesPage() {
  return (
    <GamePageShell
      eyebrow="Puzzle Zone"
      title="Puzzles"
      description="A placeholder page for logic boards, matching games, sequence challenges, and pattern-based play."
      modes={["Text", "Visual"]}
      aside={
        <div className="info-card">
          <h3>Ideas for later</h3>
          <ul className="feature-list">
            <li>Sudoku-style grids</li>
            <li>Sequence completion</li>
            <li>Drag-and-drop pattern puzzles</li>
          </ul>
        </div>
      }
    >
      <GamePlaceholderPanel
        title="Puzzles Starter Layout"
        summary="This shared shell lets us add a specific puzzle experience later without reworking the navigation or responsive page frame."
        checklist={[
          "Room for the main game board",
          "Slot for rules and hints",
          "Consistent close-to-hub behavior",
        ]}
      />
    </GamePageShell>
  );
}
