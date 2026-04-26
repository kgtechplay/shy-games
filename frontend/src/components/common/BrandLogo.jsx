export function BrandLogo({ compact = false }) {
  return (
    <div className={`brand-logo ${compact ? "brand-logo--compact" : ""}`}>
      <img className="brand-logo__image" src="/assets/Shy Logo.png" alt="Shy Games logo" />
      <div>
        <p className="brand-logo__name">Shy Games</p>
        {!compact ? (
          <p className="brand-logo__tagline">Playful challenges for curious young minds.</p>
        ) : null}
      </div>
    </div>
  );
}
