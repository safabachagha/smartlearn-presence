import { useEffect, useState } from "react";
import { NavLink } from "react-router-dom";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { Activity, User, ScanFace, GraduationCap } from "lucide-react";
import Sidebar from "./Sidebar";
import Topbar from "./Topbar";
import CommandPalette from "./CommandPalette";
import PageTransition from "./PageTransition";
import { useAuth } from "../context/AuthContext";

const TEACHER_LINKS = [
  { to: "/profil", label: "Profil", icon: User },
  { to: "/tableau-de-bord", label: "Tableau de bord", icon: Activity },
  { to: "/classes", label: "Classes & Cours", icon: GraduationCap },
];

const STUDENT_LINKS = [
  { to: "/profil", label: "Profil", icon: User },
  { to: "/espace-etudiant", label: "Présence & RGPD", icon: ScanFace },
];

function HorizontalNav({ links }) {
  return (
    <nav className="border-b border-line dark:border-darkline bg-white/80 dark:bg-darkbg/80 backdrop-blur sticky top-[69px] z-10 px-5 lg:px-8 hidden lg:block overflow-x-auto">
      <ul className="flex items-center gap-6 h-12">
        {links.map(({ to, label, icon: Icon }) => (
          <li key={to}>
            <NavLink
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-2 text-[13px] font-semibold whitespace-nowrap h-12 border-b-2 transition-colors ${
                  isActive
                    ? "text-primary border-primary"
                    : "text-muted border-transparent hover:text-ink dark:hover:text-white"
                }`
              }
            >
              <Icon size={16} />
              {label}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  );
}

export default function Layout({ title, breadcrumb, children }) {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [layoutMode, setLayoutMode] = useState(() => localStorage.getItem("smartlearn.layout") || "vertical");

  const toggleLayout = () => {
    const newMode = layoutMode === "vertical" ? "horizontal" : "vertical";
    setLayoutMode(newMode);
    localStorage.setItem("smartlearn.layout", newMode);
  };

  useEffect(() => {
    function onKeyDown(e) {
      const isK = e.key === "k" || e.key === "K";
      if ((e.metaKey || e.ctrlKey) && isK) {
        e.preventDefault();
        setPaletteOpen((v) => !v);
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, []);

  const links = user?.role === "teacher" ? TEACHER_LINKS : STUDENT_LINKS;

  return (
    <div className="min-h-screen bg-white dark:bg-darkbg lg:flex lg:flex-row flex-col">

      {/* Spacer desktop pour réserver la place de la sidebar dans le flex */}
      {/* La Sidebar est fixed sur mobile (drawer hors flux), static sur desktop */}
      <div
        className={`${layoutMode === "horizontal" ? "lg:hidden" : ""}
          relative hidden lg:block shrink-0
          ${isCollapsed ? "w-[72px]" : "w-[256px]"}
          transition-all duration-300
        `}
      >
        <Sidebar open={open} onClose={() => setOpen(false)} isCollapsed={isCollapsed} />

        {/* Bouton collapse */}
        <button
          onClick={() => setIsCollapsed(!isCollapsed)}
          aria-label={isCollapsed ? "Agrandir" : "Réduire"}
          className="hidden lg:flex absolute top-10 -right-3
            h-6 w-6 items-center justify-center z-50
            rounded-full bg-white border border-slate-200
            text-slate-400 shadow-sm
            hover:text-primary hover:border-primary/40
            transition-all duration-150"
        >
          {isCollapsed ? <ChevronRight size={13} /> : <ChevronLeft size={13} />}
        </button>
      </div>

      {/* Sidebar mobile : le drawer est fixed (hors flux), rendu séparément */}
      {/* pour éviter que le useEffect du polling tourne deux fois sur desktop */}
      <div className="lg:hidden">
        <Sidebar open={open} onClose={() => setOpen(false)} isCollapsed={false} />
      </div>

      <div className="flex-1 min-w-0 flex flex-col">
        <Topbar
          title={title}
          breadcrumb={breadcrumb}
          onMenuClick={() => setOpen(true)}
          onSearchClick={() => setPaletteOpen(true)}
          onToggleLayout={toggleLayout}
        />

        {layoutMode === "horizontal" && <HorizontalNav links={links} />}

        <main className="px-4 sm:px-5 lg:px-8 py-6 w-full max-w-6xl">
          <PageTransition>{children}</PageTransition>
        </main>
      </div>

      <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} />
    </div>
  );
}
