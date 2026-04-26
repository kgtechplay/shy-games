import { useEffect, useState } from "react";
import { ScreenFrame } from "../../../components/layout/ScreenFrame";
import { BrandLogo } from "../../../components/common/BrandLogo";
import { PrimaryButton } from "../../../components/common/PrimaryButton";
import { useAuth } from "../../../app/AuthContext";
import { GameCard } from "../../games/components/GameCard";
import { fetchGames } from "../../../services/games";

export function HubPage() {
  const { session, logout } = useAuth();
  const [games, setGames] = useState([]);
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadGames() {
      try {
        const payload = await fetchGames(session.accessToken);
        setGames(payload.games);
        setStatus("ready");
      } catch (requestError) {
        setError(requestError.message);
        setStatus("error");
      }
    }

    loadGames();
  }, [session.accessToken]);

  return (
    <main className="page">
      <section className="hub-shell">
        <ScreenFrame
          eyebrow="Game Hub"
          title="Choose Your Next Adventure"
          subtitle={`Welcome ${session.user.display_name}. This generic hub is driven by a game catalog, so we can keep adding experiences without rebuilding the whole app.`}
          actions={
            <PrimaryButton type="button" variant="ghost" onClick={logout}>
              Log Out
            </PrimaryButton>
          }
        >
          <div className="hub-branding">
            <BrandLogo compact />
            <img className="hub-branding__banner" src="/assets/Shy_Banner.png" alt="Shy Games banner" />
          </div>
          <div className="hub-summary">
            <div className="stat-card">
              <span className="stat-card__value">{games.length}</span>
              <span className="stat-card__label">Starter game slots</span>
            </div>
            <div className="stat-card">
              <span className="stat-card__value">Audio</span>
              <span className="stat-card__label">Supported across selected games</span>
            </div>
            <div className="stat-card">
              <span className="stat-card__value">Flexible</span>
              <span className="stat-card__label">Each game can evolve independently</span>
            </div>
          </div>
          {status === "loading" ? <div className="status-card">Loading games...</div> : null}
          {status === "error" ? <div className="status-card status-card--error">{error}</div> : null}
          {status === "ready" ? (
            <div className="game-grid">
              {games.map((game) => (
                <GameCard key={game.id} game={game} />
              ))}
            </div>
          ) : null}
        </ScreenFrame>
      </section>
    </main>
  );
}
