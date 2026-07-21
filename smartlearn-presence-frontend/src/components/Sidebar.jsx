import { NavLink } from "react-router-dom";
import {
  UserRound,
  LayoutDashboard,
  ScanFace,
  Settings2,
  LogOut,
  X,
  Activity,
  Sparkles,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import espritLogo from "../assets/esprit-logo.png";

export const TEACHER_LINKS = [
  { to: "/profil", label: "Profil", icon: UserRound },
  { to: "/tableau-de-bord", label: "Tableau de bord", icon: LayoutDashboard },
  { to: "/engagement", label: "Engagement de la classe", icon: Activity },
  { to: "/configuration", label: "Configuration", icon: Settings2 },
];

export const STUDENT_LINKS = [
  { to: "/profil", label: "Profil", icon: UserRound },
  { to: "/espace-etudiant", label: "Rejoindre un cours & RGPD", icon: ScanFace },
  { to: "/engagement", label: "Mon engagement", icon: Activity },
  { to: "/recommandations", label: "Recommandations IA", icon: Sparkles },
];

export default function Sidebar({ open, onClose, isCollapsed }) {
  const { user, logout } = useAuth();
  const links = user?.role === "teacher" ? TEACHER_LINKS : STUDENT_LINKS;

  return (
    <>
      {/* Fond sombre (Mobile) */}
      {open && (
        <div
          onClick={onClose}
          className="fixed inset-0 z-30 bg-black/40 backdrop-blur-sm lg:hidden"
        />
      )}

      <aside
        className={`
          flex flex-col h-full min-h-screen
          bg-white dark:bg-darksurface
          transition-all duration-300 ease-in-out
          fixed z-40 inset-y-0 left-0
          lg:static lg:translate-x-0
          ${open ? "translate-x-0 shadow-2xl" : "-translate-x-full"}
          ${isCollapsed ? "w-[72px]" : "w-[256px]"}
        `}
        style={{ borderRight: "1px solid #e5e7eb" }}
      >
        {/* ── Header ─────────────────────────────────── */}
        <div
          className={`flex items-center h-[80px] px-5 shrink-0
            ${isCollapsed ? "justify-center" : "justify-between"}`}
        >
          {isCollapsed ? (
            <div className="w-10 h-10 rounded-xl bg-primary flex items-center justify-center text-white font-bold text-sm select-none">
              E
            </div>
          ) : (
            <img src={espritLogo} alt="ESPRIT" className="h-14 w-auto object-contain" />
          )}

          {/* Fermer sur mobile uniquement */}
          {!isCollapsed && (
            <button
              className="lg:hidden text-muted hover:text-ink transition-colors"
              onClick={onClose}
              aria-label="Fermer"
            >
              <X size={18} />
            </button>
          )}
        </div>

        {/* ── Navigation ─────────────────────────────── */}
        <nav className="flex-1 overflow-y-auto overflow-x-hidden py-4 px-3 space-y-1">
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => onClose()}
              title={isCollapsed ? label : ""}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg py-2.5 font-medium text-[13px] transition-all duration-150
                ${isCollapsed ? "justify-center px-2" : "px-3"}
                ${
                  isActive
                    ? "bg-red-50 dark:bg-white/10 text-primary font-semibold"
                    : "text-slate-500 dark:text-white/60 hover:bg-slate-50 dark:hover:bg-white/5 hover:text-slate-800 dark:hover:text-white"
                }`
              }
            >
              <Icon size={18} className="shrink-0" />
              {!isCollapsed && <span className="truncate">{label}</span>}
            </NavLink>
          ))}
        </nav>

        {/* ── Déconnexion ────────────────────────────── */}
        <div className="shrink-0 border-t border-line dark:border-darkline py-3 px-3">
          <button
            onClick={logout}
            title={isCollapsed ? "Se déconnecter" : ""}
            className={`flex w-full items-center gap-3 rounded-lg py-2.5 text-[13px] font-medium
              text-red-500 hover:bg-red-50 dark:hover:bg-white/5 transition-colors
              ${isCollapsed ? "justify-center px-2" : "px-3"}`}
          >
            <LogOut size={18} className="shrink-0" />
            {!isCollapsed && <span>Se déconnecter</span>}
          </button>
        </div>
      </aside>
    </>
  );
}
