export function GamePlaceholderPanel({ title, summary, checklist }) {
  return (
    <div className="placeholder-panel">
      <div className="placeholder-panel__header">
        <p className="placeholder-panel__eyebrow">Placeholder Experience</p>
        <h2>{title}</h2>
        <p>{summary}</p>
      </div>
      <div className="placeholder-panel__grid">
        <section className="info-card">
          <h3>What this starter page already gives you</h3>
          <ul className="feature-list">
            {checklist.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </section>
        <section className="info-card">
          <h3>What we can plug in next</h3>
          <ul className="feature-list">
            <li>Game-specific rules, timers, scoring, and progress</li>
            <li>Backend API calls for sessions, hints, and save state</li>
            <li>Audio controls where the game needs voice interaction</li>
          </ul>
        </section>
      </div>
    </div>
  );
}
