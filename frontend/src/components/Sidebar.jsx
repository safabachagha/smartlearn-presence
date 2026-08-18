import { NavLink, useLocation, useNavigate } from "react-router-dom";
import { useEffect, useState, useCallback } from "react";
import {
  KeyRound, Settings2, LogOut, X, Activity, User,
  ChevronDown, ChevronRight, FolderOpen, BookOpen, Play,
  PlusCircle, Loader2, ScanFace, Sparkles, GraduationCap,
  Wifi, Users, BookMarked, ShieldCheck, Bell, FileQuestion
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";
import espritLogo from "../assets/esprit-logo.png";

// ─── Liens statiques communs ────────────────────────────────────────────────
const COMMON_LINKS = [
  { to: "/profil", label: "Profil", icon: User },
];

const TEACHER_BOTTOM_LINKS = [];


// ─── Badge LIVE animé ─────────────────────────────────────────────────────────
function LiveBadge() {
  return (
    <span className="inline-flex items-center gap-1 text-[9px] font-extrabold bg-emerald-500 text-white px-1.5 py-0.5 rounded-full ml-auto shrink-0 animate-pulse">
      <span className="w-1.5 h-1.5 rounded-full bg-white inline-block" />
      LIVE
    </span>
  );
}

// ─── Badge état séance étudiant ───────────────────────────────────────────────
function SessionBadge({ status, hasQuiz, hasSummary }) {
  if (status === "active") return <LiveBadge />;
  if (status === "ended" && hasQuiz)
    return <span className="text-[9px] font-bold bg-indigo-100 text-indigo-700 px-1.5 py-0.5 rounded-full ml-auto shrink-0">Quiz</span>;
  if (status === "ended" && hasSummary)
    return <span className="text-[9px] font-bold bg-teal-100 text-teal-700 px-1.5 py-0.5 rounded-full ml-auto shrink-0">Résumé</span>;
  return null;
}

// ─── Item de navigation simple ────────────────────────────────────────────────
function NavItem({ to, label, icon: Icon, isCollapsed, badge, onClick }) {
  return (
    <NavLink
      to={to}
      onClick={onClick}
      title={isCollapsed ? label : ""}
      className={({ isActive }) =>
        `flex items-center gap-2.5 rounded-lg py-2 font-medium text-[12.5px] transition-all duration-150
        ${isCollapsed ? "justify-center px-2" : "px-3"}
        ${isActive
          ? "bg-red-50 dark:bg-white/10 text-primary font-semibold"
          : "text-slate-700 dark:text-white/80 hover:bg-slate-50 dark:hover:bg-white/5 hover:text-slate-900 dark:hover:text-white"
        }`
      }
    >
      <Icon size={16} className="shrink-0" />
      {!isCollapsed && <span className="truncate flex-1">{label}</span>}
      {!isCollapsed && badge}
    </NavLink>
  );
}

// ─── Navigation hiérarchique ENSEIGNANT ──────────────────────────────────────
function TeacherHierarchicalNav({ isCollapsed, onClose }) {
  const { token } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [classes, setClasses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [expanded, setExpanded] = useState({}); // classId ou courseId → bool
  const [coursesMap, setCoursesMap] = useState({}); // classId → courses[]
  const [sessionsMap, setSessionsMap] = useState({}); // courseId → sessions[]
  const [loadingMap, setLoadingMap] = useState({}); // id → bool

  // Charger les classes au montage
  const loadClasses = useCallback(async () => {
    try {
      const data = await api.getClasses(token);
      setClasses(data || []);
    } catch { /* silencieux */ }
    finally { setLoading(false); }
  }, [token]);

  useEffect(() => { loadClasses(); }, [loadClasses]);

  // Toggle expansion d'une classe → charger ses cours
  const toggleClass = async (classId) => {
    const isOpen = expanded[classId];
    setExpanded(prev => ({ ...prev, [classId]: !isOpen }));
    if (!isOpen && !coursesMap[classId]) {
      setLoadingMap(prev => ({ ...prev, [classId]: true }));
      try {
        const data = await api.getCourses(classId, token);
        setCoursesMap(prev => ({ ...prev, [classId]: data || [] }));
      } catch { /* silencieux */ }
      finally { setLoadingMap(prev => ({ ...prev, [classId]: false })); }
    }
  };

  // Toggle expansion d'un cours → charger ses séances
  const toggleCourse = async (courseId) => {
    const isOpen = expanded[courseId];
    setExpanded(prev => ({ ...prev, [courseId]: !isOpen }));
    if (!isOpen && !sessionsMap[courseId]) {
      setLoadingMap(prev => ({ ...prev, [courseId]: true }));
      try {
        const data = await api.getCourseSessions(courseId, token);
        setSessionsMap(prev => ({ ...prev, [courseId]: data || [] }));
      } catch { /* silencieux */ }
      finally { setLoadingMap(prev => ({ ...prev, [courseId]: false })); }
    }
  };

  if (isCollapsed) {
    return (
      <div className="flex flex-col items-center gap-2 py-2">
        <button
          onClick={() => navigate("/classes")}
          title="Mes Classes"
          className="p-2 rounded-lg text-slate-500 hover:bg-slate-50 hover:text-slate-800 transition-colors"
        >
          <GraduationCap size={18} />
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-1">
      {/* En-tête section + bouton nouvelle classe */}
      <div className="flex items-center justify-between px-3 py-1.5">
        <span className="text-[10px] font-extrabold uppercase tracking-widest text-slate-400">Mes Classes</span>
        <button
          onClick={() => { navigate("/classes"); onClose(); }}
          title="Gérer les classes"
          className="p-1 rounded-md text-slate-400 hover:text-primary hover:bg-red-50 transition-colors"
        >
          <PlusCircle size={13} />
        </button>
      </div>

      {loading && (
        <div className="flex items-center gap-2 px-3 py-2 text-slate-400">
          <Loader2 size={13} className="animate-spin" />
          <span className="text-[11px]">Chargement…</span>
        </div>
      )}

      {!loading && classes.length === 0 && (
        <button
          onClick={() => { navigate("/classes"); onClose(); }}
          className="w-full text-left px-3 py-2 text-[11px] text-slate-400 hover:text-primary hover:bg-red-50 rounded-lg transition-colors"
        >
          + Créer votre première classe
        </button>
      )}

      {/* Arbre : Classe → Cours → Séance */}
      {classes.map((cls) => (
        <div key={cls.id}>
          {/* ── Niveau 1 : Classe ── */}
          <button
            onClick={() => toggleClass(cls.id)}
            className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-[12.5px] font-semibold text-slate-700 dark:text-white/80 hover:bg-slate-50 dark:hover:bg-white/5 hover:text-slate-900 transition-colors"
          >
            {expanded[cls.id] ? <ChevronDown size={13} className="shrink-0 text-slate-500" /> : <ChevronRight size={13} className="shrink-0 text-slate-500" />}
            <GraduationCap size={14} className="shrink-0 text-slate-500" />
            <span className="truncate flex-1 text-left">{cls.name}</span>
            {cls.level && <span className="text-[9px] font-bold bg-slate-100 text-slate-500 px-1.5 py-0.5 rounded shrink-0">{cls.level}</span>}
            {loadingMap[cls.id] && <Loader2 size={11} className="animate-spin text-slate-400 shrink-0" />}
          </button>

          {/* ── Niveau 2 : Cours ── */}
          {expanded[cls.id] && (
            <div className="ml-4 border-l border-slate-100 dark:border-white/10 pl-2 space-y-0.5">
              {(coursesMap[cls.id] || []).length === 0 && !loadingMap[cls.id] && (
                <button
                  onClick={() => { navigate("/classes"); onClose(); }}
                  className="w-full text-left px-2 py-1.5 text-[11px] text-slate-400 hover:text-primary transition-colors rounded-md"
                >
                  + Ajouter un cours
                </button>
              )}
              {(coursesMap[cls.id] || []).map((course) => (
                <div key={course.id} className="flex items-center gap-1">
                  {/* Clic sur le cours → page dédiée avec cartes de séances */}
                  <NavLink
                    to={`/enseignant/cours/${course.id}`}
                    onClick={onClose}
                    className={({ isActive }) =>
                      `flex-1 flex items-center gap-2 px-2 py-1.5 rounded-lg text-[12px] font-medium transition-colors min-w-0
                      ${isActive
                        ? "bg-red-50 text-primary font-semibold"
                        : "text-slate-600 dark:text-white/70 hover:bg-slate-50 dark:hover:bg-white/5 hover:text-slate-900"
                      }`
                    }
                  >
                    <BookOpen size={13} className="shrink-0 text-slate-500" />
                    <span className="truncate flex-1 text-left">{course.title}</span>
                  </NavLink>
                  {/* Bouton + séparé du NavLink pour éviter les conflits de clic */}
                  <button
                    onClick={() => { navigate(`/tableau-de-bord?new_session=1&course_id=${course.id}`); onClose(); }}
                    title="Nouvelle séance dans ce cours"
                    className="shrink-0 w-6 h-6 flex items-center justify-center rounded-md text-slate-400 hover:text-primary hover:bg-red-50 transition-colors"
                  >
                    <PlusCircle size={12} />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

// ─── Navigation plate ÉTUDIANT ────────────────────────────────────────────────
function StudentCoursesNav({ isCollapsed, onClose }) {
  const { token } = useAuth();
  const location = useLocation();
  const [courses, setCourses] = useState([]);
  const [loading, setLoading] = useState(true);

  const loadData = useCallback(async () => {
    try {
      const coursesData = await api.studentCourses(token).catch(() => []);
      setCourses(coursesData || []);
    } catch { /* silencieux */ }
    finally { setLoading(false); }
  }, [token]); // token dans les dépendances

  useEffect(() => {
    loadData();
    const id = setInterval(loadData, 3000);
    return () => clearInterval(id);
  }, [loadData]);

  if (isCollapsed) return null;

  return (
    <div className="space-y-1">
      <div className="px-3 py-1.5">
        <span className="text-[10px] font-extrabold uppercase tracking-widest text-slate-400">Mes Cours</span>
      </div>

      {loading && (
        <div className="flex items-center gap-2 px-3 py-2 text-slate-400">
          <Loader2 size={13} className="animate-spin" />
          <span className="text-[11px]">Chargement…</span>
        </div>
      )}

      {!loading && courses.length === 0 && (
        <p className="px-3 py-2 text-[11px] text-slate-400">
          Aucun cours disponible. Demandez à votre enseignant de vous assigner à une classe.
        </p>
      )}

      {courses.map((course) => {
        const isActive = location.pathname === `/etudiant/cours/${course.id}`;
        return (
          <NavLink
            key={course.id}
            to={`/etudiant/cours/${course.id}`}
            onClick={onClose}
            className={({ isActive }) =>
              `w-full flex items-center gap-2 px-3 py-2 rounded-lg text-[12.5px] font-semibold transition-colors
              ${isActive
                ? "bg-red-50 text-primary"
                : "text-slate-700 dark:text-white/80 hover:bg-slate-50 dark:hover:bg-white/5 hover:text-slate-900"
              }`
            }
          >
            <BookMarked size={13} className="shrink-0 text-primary/70" />
            <div className="flex-1 text-left overflow-hidden">
              <p className="truncate">{course.title}</p>
              {course.teacher_name && (
                <p className="text-[10px] text-slate-500 truncate font-normal">Prof. {course.teacher_name}</p>
              )}
            </div>
            {course.active_session_id && <LiveBadge />}
          </NavLink>
        );
      })}
    </div>
  );
}

// ─── Sidebar principale ───────────────────────────────────────────────────────

export default function Sidebar({ open, onClose, isCollapsed }) {
  const { user, logout, token } = useAuth();
  const [unreadNotifs, setUnreadNotifs] = useState(0);

  useEffect(() => {
    if (!token) return;
    const checkNotifs = async () => {
      try {
        const data = await api.getNotifications(token, 10);
        if (data) setUnreadNotifs(data.unread_count || 0);
      } catch { /* silencieux */ }
    };
    checkNotifs();
    const interval = setInterval(checkNotifs, 2500);
    return () => clearInterval(interval);
  }, [token]);
  const isTeacher = user?.role === "teacher";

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
        <nav className="flex-1 overflow-y-auto overflow-x-hidden py-3 px-3 space-y-1">
          {/* Profil (commun) */}
          <NavItem
            to="/profil"
            label="Profil"
            icon={User}
            isCollapsed={isCollapsed}
            onClick={onClose}
          />

          {/* Notifications */}
          <NavItem
            to="/notifications"
            label="Notifications"
            icon={Bell}
            isCollapsed={isCollapsed}
            onClick={onClose}
            badge={
              unreadNotifs > 0 ? (
                <span className="ml-auto px-1.5 py-0.5 text-[10px] font-black rounded-full bg-primary text-white animate-pulse">
                  {unreadNotifs}
                </span>
              ) : null
            }
          />

          {/* Réclamations */}
          <NavItem
            to="/reclamations"
            label="Réclamations"
            icon={FileQuestion}
            isCollapsed={isCollapsed}
            onClick={onClose}
          />

          {/* Séparateur */}
          {!isCollapsed && <div className="border-t border-slate-100 dark:border-white/10 my-2" />}

          {/* Navigation spécifique au rôle */}
          {user?.role === "admin" ? (
            <>
              <NavItem to="/admin" label="Administration" icon={ShieldCheck} isCollapsed={isCollapsed} onClick={onClose} />
            </>
          ) : isTeacher ? (
            <>
              {/* Tableau de bord général */}
              <NavItem
                to="/tableau-de-bord"
                label="Tableau de bord"
                icon={Activity}
                isCollapsed={isCollapsed}
                onClick={onClose}
              />

              {!isCollapsed && <div className="border-t border-slate-100 dark:border-white/10 my-2" />}

              {/* Navigation hiérarchique Classes > Cours > Séances */}
              <TeacherHierarchicalNav isCollapsed={isCollapsed} onClose={onClose} />
            </>
          ) : (
            <>
              {/* Navigation plate Mes Cours */}
              <StudentCoursesNav isCollapsed={isCollapsed} onClose={onClose} />

              {!isCollapsed && <div className="border-t border-slate-100 dark:border-white/10 my-2" />}

              {/* Liens bas de page étudiant */}
              <NavItem to="/espace-etudiant" label="Présence & RGPD" icon={ScanFace} isCollapsed={isCollapsed} onClick={onClose} />
            </>
          )}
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
