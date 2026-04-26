import { GamePlaceholderPanel } from "../../../components/GamePlaceholderPanel";
import { GamePageShell } from "../../../layout/GamePageShell";

export function MathsPage() {
  return (
    <GamePageShell
      eyebrow="Numbers Lab"
      title="Maths"
      description="A placeholder page for arithmetic drills, number patterns, timed rounds, and confidence-building challenges."
      modes={["Text", "Audio", "Mixed"]}
      aside={
        <div className="info-card">
          <h3>Possible modules</h3>
          <ul className="feature-list">
            <li>Mental math rounds</li>
            <li>Audio-led number challenges</li>
            <li>Progressive difficulty and streak scoring</li>
          </ul>
        </div>
      }
    >
      <GamePlaceholderPanel
        title="Maths Starter Layout"
        summary="The layout already supports a main challenge area and a side panel for goals, score, and timed-mode details."
        checklist={[
          "Flexible shell for drills or multi-step problems",
          "Audio-capable mode indicators",
          "Shared responsive frame for future tools",
        ]}
      />
    </GamePageShell>
  );
}
