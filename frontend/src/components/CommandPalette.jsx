import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Search,
  UserRound,
  LayoutDashboard,
  ScanFace,
  Settings2,
  Activity,
  Sparkles,
  CornerDownLeft,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const TEACHER_ITEMS = [
  { to: "/profil", label: "Profil", hint: "Vos informations de compte", icon: UserRound },
  { to: "/tableau-de-bord", label: "Tableau de bord", hint: "Créer et piloter vos séances", icon: LayoutDashboard },
  { to: "/engagement", label: "Engagement de la classe", hint: "Score d'engagement en temps réel", icon: Activity },
  { to: "/configuration", label: "Configuration", hint: "Seuil de reconnaissance, durée des séances", icon: Settings2 },
];

const STUDENT_ITEMS = [
  { to: "/profil", label: "Profil", hint: "Vos informations de compte", icon: UserRound },
  { to: "/espace-etudiant", label: "Rejoindre un cours & RGPD", hint: "Pointage par reconnaissance faciale", icon: ScanFace },
  { to: "/engagement", label: "Mon engagement", hint: "Votre évolution au fil des séances", icon: Activity },
  { to: "/recommandations", label: "Recommandations IA", hint: "Pipeline RAG pédagogique", icon: Sparkles },
];

export default function CommandPalette({ open, onClose }) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const inputRef = useRef(null);

  const items = user?.role === "teacher" ? TEACHER_ITEMS : STUDENT_ITEMS;
  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (i) => i.label.toLowerCase().includes(q) || i.hint.toLowerCase().includes(q)
    );
  }, [query, items]);

  useEffect(() => {
    if (open) {
      setQuery("");
      setActive(0);
      setTimeout(() => inputRef.current?.focus(), 10);
    }
  }, [open]);

  useEffect(() => setActive(0), [query]);

  const go = (to) => {
    navigate(to);
    onClose();
  };

  const onKeyDown = (e) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActive((a) => Math.min(a + 1, filtered.length - 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActive((a) => Math.max(a - 1, 0));
    } else if (e.key === "Enter" && filtered[active]) {
      go(filtered[active].to);
    } else if (e.key === "Escape") {
      onClose();
    }
  };

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-[90] flex items-start justify-center pt-[14vh] px-4 bg-black/40 backdrop-blur-sm" onMouseDown={onClose}>
      <div
        className="animate-rise w-full max-w-lg rounded-xl border border-line dark:border-darkline bg-white dark:bg-darksurface shadow-pop overflow-hidden"
        onMouseDown={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-3 border-b border-line dark:border-darkline px-4 py-3">
          <Search size={16} className="text-muted shrink-0" />
          <input
            ref={inputRef}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={onKeyDown}
            placeholder="Aller à…"
            className="flex-1 bg-transparent text-[14px] outline-none placeholder:text-muted dark:text-white"
          />
          <kbd className="text-[10px] font-bold border border-line dark:border-darkline rounded px-1.5 py-0.5 text-muted">
            Échap
          </kbd>
        </div>

        <ul className="max-h-72 overflow-y-auto py-2">
          {filtered.length === 0 && (
            <li className="px-4 py-6 text-center text-[13px] text-muted">Aucun résultat.</li>
          )}
          {filtered.map(({ to, label, hint, icon: Icon }, i) => (
            <li key={to}>
              <button
                onMouseEnter={() => setActive(i)}
                onClick={() => go(to)}
                className={`flex w-full items-center gap-3 px-4 py-2.5 text-left transition-colors ${
                  i === active ? "bg-primary-light" : ""
                }`}
              >
                <Icon size={16} className={i === active ? "text-primary" : "text-muted"} />
                <span className="flex-1 min-w-0">
                  <span className={`block text-[13px] font-semibold truncate ${i === active ? "text-primary" : "text-ink dark:text-white"}`}>
                    {label}
                  </span>
                  <span className="block text-[11px] text-muted truncate">{hint}</span>
                </span>
                {i === active && <CornerDownLeft size={13} className="text-primary shrink-0" />}
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
