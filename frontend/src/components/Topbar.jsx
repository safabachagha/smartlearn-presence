import { useState, useRef, useEffect } from "react";
import { Menu, ChevronDown, LogOut, UserRound, Search, Moon, Sun, Columns, KeyRound } from "lucide-react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { getBackendHost } from "../lib/api";
import { useTheme } from "../context/ThemeContext";

const ACADEMIC_YEAR = "2026/2027";

export default function Topbar({ title, breadcrumb, onMenuClick, onSearchClick, onToggleLayout }) {
  const { user, logout } = useAuth();
  const { theme, toggle } = useTheme();
  const [menuOpen, setMenuOpen] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    function onClick(e) {
      if (ref.current && !ref.current.contains(e.target)) setMenuOpen(false);
    }
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  return (
    <header className="sticky top-0 z-20 flex items-center justify-between gap-3 border-b border-line dark:border-darkline bg-white/90 dark:bg-darkbg/90 backdrop-blur px-5 lg:px-8 py-3.5">
      <div className="flex items-center gap-3 min-w-0">
        <button
          onClick={onMenuClick}
          className="lg:hidden text-ink dark:text-white shrink-0"
          aria-label="Ouvrir le menu"
        >
          <Menu size={22} />
        </button>
        <div className="min-w-0">
          <p className="text-[12px] text-muted truncate">
            Intranet <span className="mx-1 text-line">•</span> {breadcrumb}
          </p>
          <h2 className="text-[18px] font-bold text-ink dark:text-white leading-tight truncate">{title}</h2>
        </div>
      </div>

      <button
        onClick={onSearchClick}
        className="hidden md:flex items-center gap-2 flex-1 max-w-xs rounded-lg border border-line dark:border-darkline bg-sidebar dark:bg-darksurface px-3.5 py-2 text-[13px] text-muted hover:border-primary/40 transition-colors"
      >
        <Search size={15} />
        <span className="flex-1 text-left">Rechercher sur la page…</span>
        <kbd className="text-[10px] font-bold border border-line dark:border-darkline rounded px-1.5 py-0.5">
          Ctrl K
        </kbd>
      </button>

      <div className="flex items-center gap-3 shrink-0">
        <button
          onClick={onSearchClick}
          className="md:hidden text-muted"
          aria-label="Rechercher"
        >
          <Search size={19} />
        </button>

        {onToggleLayout && (
          <button
            onClick={onToggleLayout}
            title="Changer la disposition"
            aria-label="Changer la disposition"
            className="flex h-9 w-9 items-center justify-center rounded-full border border-line dark:border-darkline text-muted hover:text-primary hover:border-primary/40 transition-colors"
          >
            <Columns size={16} />
          </button>
        )}

        <button
          onClick={toggle}
          aria-label={theme === "dark" ? "Passer en thème clair" : "Passer en thème sombre"}
          className="flex h-9 w-9 items-center justify-center rounded-full border border-line dark:border-darkline text-muted hover:text-primary hover:border-primary/40 transition-colors"
        >
          {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
        </button>

        <div className="hidden sm:block text-right">
          <p className="text-[12px] font-semibold text-ink dark:text-white">Année {ACADEMIC_YEAR}</p>
          <p className="text-[11px] text-muted">
            {user?.role === "admin" ? "Espace Administration" : user?.role === "teacher" ? "Espace Enseignant" : "Espace Étudiant"}
          </p>
        </div>

        <div className="relative" ref={ref}>
          <button
            onClick={() => setMenuOpen((v) => !v)}
            className="flex items-center gap-2 rounded-full border border-line dark:border-darkline pl-1 pr-2.5 py-1 hover:bg-sidebar dark:hover:bg-darksurface transition-colors"
          >
            {user?.photo_url ? (
              <img
                src={`${getBackendHost()}${user.photo_url}`}
                alt="Photo"
                className="h-7 w-7 rounded-full object-cover"
              />
            ) : (
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-primary text-white text-[12px] font-bold">
                {user?.full_name?.[0]?.toUpperCase() || "?"}
              </span>
            )}
            <ChevronDown size={14} className="text-muted" />
          </button>
          {menuOpen && (
            <div className="animate-rise absolute right-0 mt-2 w-52 rounded-lg border border-line dark:border-darkline bg-white dark:bg-darksurface shadow-pop overflow-hidden">
              <div className="px-4 py-3 border-b border-line dark:border-darkline">
                <p className="text-[13px] font-semibold text-ink dark:text-white truncate">{user?.full_name}</p>
                <p className="text-[11px] text-muted truncate">{user?.email}</p>
              </div>
              <Link
                to="/changer-mot-de-passe"
                onClick={() => setMenuOpen(false)}
                className="flex items-center gap-2 px-4 py-2.5 text-[13px] text-body dark:text-white/80 hover:bg-sidebar dark:hover:bg-white/5"
              >
                <KeyRound size={15} /> Changer le mot de passe
              </Link>
              <button
                onClick={logout}
                className="flex w-full items-center gap-2 px-4 py-2.5 text-[13px] text-danger-text hover:bg-danger-bg"
              >
                <LogOut size={15} /> Déconnexion
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
