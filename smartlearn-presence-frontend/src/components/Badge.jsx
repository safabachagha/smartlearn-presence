const VARIANTS = {
  active: "bg-success-bg text-success-text",
  ended: "bg-danger-bg text-danger-text",
  pending: "bg-warning-bg text-warning-text",
  info: "bg-info-bg text-info-text",
  neutral: "bg-sidebar text-muted",
};

const LABELS = {
  active: "En cours",
  ended: "Terminée",
  pending: "En attente",
};

export default function Badge({ variant = "neutral", children, dot = false }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-bold tracking-wide ${VARIANTS[variant] || VARIANTS.neutral}`}
    >
      {dot && (
        <span className="relative flex h-1.5 w-1.5">
          {variant === "active" && (
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-success opacity-75" />
          )}
          <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-current" />
        </span>
      )}
      {children ?? LABELS[variant]}
    </span>
  );
}
