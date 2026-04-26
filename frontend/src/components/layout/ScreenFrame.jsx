export function ScreenFrame({ eyebrow, title, subtitle, children, actions, lead }) {
  return (
    <div className="screen-frame">
      <header className="screen-frame__header">
        <div>
          {lead ? <div className="screen-frame__lead">{lead}</div> : null}
          {eyebrow ? <p className="screen-frame__eyebrow">{eyebrow}</p> : null}
          <h1 className="screen-frame__title">{title}</h1>
          {subtitle ? <p className="screen-frame__subtitle">{subtitle}</p> : null}
        </div>
        {actions ? <div className="screen-frame__actions">{actions}</div> : null}
      </header>
      {children}
    </div>
  );
}
