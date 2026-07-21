export default function Card({ title, icon: Icon, accent = true, actions, children, className = "", bodyClassName = "" }) {
  return (
    <section className={`rounded-xl border border-line dark:border-darkline bg-white dark:bg-darksurface shadow-card overflow-hidden ${className}`}>
      {accent && <div className="accent-bar shrink-0" />}
      {(title || actions) && (
        <header className="flex items-center justify-between gap-3 px-6 pt-5 pb-4 shrink-0">
          <h3 className="flex items-center gap-2 text-[15px] font-bold text-ink dark:text-white">
            {Icon && <Icon size={18} className="text-primary" strokeWidth={2.4} />}
            {title}
          </h3>
          {actions}
        </header>
      )}
      <div className={`${title || actions ? "px-6 pb-6" : "p-6"} ${bodyClassName}`}>{children}</div>
    </section>
  );
}
