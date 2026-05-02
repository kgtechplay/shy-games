import { useNavigate } from "react-router-dom";
import { PrimaryButton } from "../../../components/common/PrimaryButton";
import { BrandLogo } from "../../../components/common/BrandLogo";
import { ScreenFrame } from "../../../components/layout/ScreenFrame";

export function GamePageShell({
  eyebrow,
  title,
  description,
  modes,
  children,
  aside,
}) {
  const navigate = useNavigate();

  return (
    <main className="page">
      <section className="game-page">
        <ScreenFrame
          lead={<BrandLogo compact />}
          eyebrow={eyebrow}
          title={title}
          subtitle={description}
          actions={
            <PrimaryButton type="button" variant="ghost" onClick={() => navigate("/hub")}>
              Close
            </PrimaryButton>
          }
        >
          {modes.length ? (
            <div className="mode-row mode-row--spaced">
              {modes.map((mode) => (
                <span key={mode} className="mode-pill">
                  {mode}
                </span>
              ))}
            </div>
          ) : null}
          <div className={`game-page__content ${aside ? "" : "game-page__content--single"}`}>
            <div className="game-page__main">{children}</div>
            {aside ? <aside className="game-page__aside">{aside}</aside> : null}
          </div>
        </ScreenFrame>
      </section>
    </main>
  );
}
