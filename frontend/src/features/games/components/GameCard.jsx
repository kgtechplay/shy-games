import { Link } from "react-router-dom";

export function GameCard({ game }) {
  const isReady = game.status === "Ready to try";

  return (
    <article
      className={`game-card game-card--${game.accent} ${isReady ? "game-card--ready" : "game-card--coming-soon"}`}
    >
      <div className="game-card__top">
        <span className="game-card__tag">{game.tag}</span>
        <span className={`game-card__status ${isReady ? "game-card__status--ready" : "game-card__status--coming-soon"}`}>
          {game.status}
        </span>
      </div>
      <div className="game-card__body">
        <h3>{game.name}</h3>
        <p>{game.description}</p>
      </div>
      {isReady ? (
        <Link className="game-card__link" to={game.path}>
          Open Game
        </Link>
      ) : (
        <span className="game-card__link game-card__link--disabled">Coming Soon</span>
      )}
    </article>
  );
}
