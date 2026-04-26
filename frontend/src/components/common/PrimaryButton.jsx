export function PrimaryButton({ children, variant = "solid", ...props }) {
  return (
    <button className={`primary-button primary-button--${variant}`} {...props}>
      {children}
    </button>
  );
}
