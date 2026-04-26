import { Link } from "react-router-dom";

export function GameCard({ game }) {
  return (
    <article className={`game-card game-card--${game.accent}`}>
      <div className="game-card__top">
        <span className="game-card__tag">{game.tag}</span>
        <span className="game-card__status">{game.status}</span>
      </div>
      <div className="game-card__body">
        <h3>{game.name}</h3>
        <p>{game.description}</p>
      </div>
      <div className="mode-row">
        {game.modes.map((mode) => (
          <span key={mode} className="mode-pill">
            {mode}
          </span>
        ))}
      </div>
      <Link className="game-card__link" to={game.path}>
        Open Game
      </Link>
    </article>
  );
}
