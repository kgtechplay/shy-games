import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ScreenFrame } from "../../../components/layout/ScreenFrame";
import { BrandLogo } from "../../../components/common/BrandLogo";
import { PrimaryButton } from "../../../components/common/PrimaryButton";
import { useAuth } from "../../../app/AuthContext";
import { GameCard } from "../../games/components/GameCard";
import { fetchGames } from "../../../services/games";
import { PolicyLinks } from "../../legal/components/LegalPage";

export function HubPage() {
  const navigate = useNavigate();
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
            <>
              {session.user?.role === "admin" ? (
                <PrimaryButton type="button" variant="ghost" onClick={() => navigate("/admin")}>
                  Admin Console
                </PrimaryButton>
              ) : null}
              <PrimaryButton type="button" variant="ghost" onClick={() => navigate("/change-password")}>
                Change Password
              </PrimaryButton>
              <PrimaryButton type="button" variant="ghost" onClick={logout}>
                Log Out
              </PrimaryButton>
            </>
          }
        >
          <div className="hub-branding">
            <BrandLogo compact />
            <img className="hub-branding__banner" src="/assets/Shy_Banner_New.png" alt="Shy Games banner" />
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
          <PolicyLinks />
        </ScreenFrame>
      </section>
    </main>
  );
}
