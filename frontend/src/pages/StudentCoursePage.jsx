import { useEffect, useState, useCallback } from "react";
import { useParams, Link, useNavigate } from "react-router-dom";
import {
  BookMarked, ArrowLeft, Loader2,
  Activity, Play, HelpCircle, FileText, AlertCircle,
  ChevronRight,
} from "lucide-react";
import Layout from "../components/Layout";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";

// ─── Badge statut séance ──────────────────────────────────────────────────────
function StatusBadge({ status }) {
  if (status === "active") {
    return (
      <span className="inline-flex items-center gap-1 text-[10px] font-extrabold bg-emerald-500 ring-2 ring-primary/30 text-white px-2 py-0.5 rounded-full animate-pulse">
        <span className="w-1.5 h-1.5 rounded-full bg-white inline-block" /> En direct
      </span>
    );
  }
  if (status === "ended") {
    return (
      <span className="text-[10px] font-bold bg-primary/10 text-primary px-2 py-0.5 rounded-full">
        ✓ Terminée
      </span>
    );
  }
  return (
    <span className="text-[10px] font-bold bg-amber-100 text-amber-700 px-2 py-0.5 rounded-full">
      ⏳ En attente
    </span>
  );
}

// ─── Carte séance ─────────────────────────────────────────────────────────────
function SessionCard({ session, index, courseTitle, teacherName, totalSessions }) {
  const navigate = useNavigate();
  const isAvailable = session.status !== "pending";
  const hasContent = session.has_summary || session.has_quiz;

  const handleClick = () => {
    if (isAvailable) navigate(`/etudiant/seances/${session.id}`);
  };

  // Couleurs d'accent selon statut
  const accentBg =
    session.status === "active"
      ? "bg-gradient-to-br from-emerald-500 to-emerald-400"
      : session.status === "ended"
        ? "bg-gradient-to-br from-primary to-red-400"
        : "bg-gradient-to-br from-slate-300 to-slate-200";

  const numBg =
    session.status === "active"
      ? "bg-emerald-100 text-emerald-700"
      : session.status === "ended"
        ? "bg-primary/10 text-primary"
        : "bg-slate-100 text-slate-500";

  return (
    <div
      onClick={handleClick}
      className={`relative bg-white rounded-2xl border overflow-hidden flex flex-col
        transition-all duration-200 animate-fadeInUp
        ${isAvailable
          ? "border-slate-200 shadow-sm hover:shadow-lg hover:-translate-y-1 hover:border-primary/40 cursor-pointer"
          : "border-slate-100 shadow-sm opacity-60 cursor-default"
        }`}
      style={{ animationDelay: `${Math.min(index * 60, 1800)}ms` }}
    >
      {/* Bande colorée en haut */}
      <div className={`h-1.5 w-full ${accentBg}`} />

      <div className={`p-5 flex flex-col gap-3 flex-1 ${session.status === "active" ? "bg-emerald-50/20" : ""}`}>

        {/* En-tête : numéro rond + titre + badge */}
        <div className="flex items-start gap-3">
          {/* Numéro de séance sous forme de puce colorée */}
          <span className={`shrink-0 w-7 h-7 rounded-full flex items-center justify-center text-[11px] font-extrabold mt-0.5 ${numBg}`}>
            {index + 1}
          </span>
          <div className="flex-1 min-w-0">
            <h3 className="text-sm font-extrabold text-slate-900 leading-snug">
              {session.title}
            </h3>
          </div>
          <StatusBadge status={session.status} />
        </div>

        {/* Infos : prof + date en colonne, icônes alignées */}
        <div className="flex flex-col gap-1.5">
          {teacherName && (
            <div className="flex items-center gap-1.5 text-[11px] text-slate-600">
              <span className="w-5 h-5 rounded-full bg-primary/10 flex items-center justify-center shrink-0">
                <Play size={8} className="text-primary ml-0.5" />
              </span>
              <span>Prof. {teacherName}</span>
            </div>
          )}
          {session.started_at && (
            <div className="flex items-center gap-1.5 text-[11px] text-slate-600">
              <span className="w-5 h-5 rounded-full bg-slate-100 flex items-center justify-center shrink-0 text-[12px] leading-none">
                🕐
              </span>
              <span>
                {new Date(session.started_at).toLocaleDateString("fr-FR")}
                {" à "}
                {new Date(session.started_at).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })}
              </span>
            </div>
          )}
        </div>

        {/* Badges contenu */}
        {hasContent && (
          <div className="flex items-center gap-1.5 flex-wrap">
            {session.has_summary && (
              <span className="inline-flex items-center gap-1 text-[10px] font-bold bg-indigo-50 text-indigo-700 px-2.5 py-1 rounded-lg border border-indigo-100">
                <FileText size={9} /> Résumé
              </span>
            )}
            {session.has_quiz && (
              <span className="inline-flex items-center gap-1 text-[10px] font-bold bg-violet-50 text-violet-700 px-2.5 py-1 rounded-lg border border-violet-100">
                <HelpCircle size={9} /> Quiz
              </span>
            )}
          </div>
        )}

        {/* Footer */}
        <div className="mt-auto pt-3 border-t border-slate-100">
          {isAvailable ? (
            <span className="inline-flex items-center gap-1 text-xs font-extrabold text-primary hover:gap-2 transition-all">
              Accéder <ChevronRight size={13} />
            </span>
          ) : (
            <span className="text-xs text-slate-400 font-medium">Bientôt disponible</span>
          )}
        </div>
      </div>
    </div>
  );
}

// ─── Page principale ──────────────────────────────────────────────────────────
export default function StudentCoursePage() {
  const { courseId } = useParams();
  const { token } = useAuth();
  const [sessions, setSessions] = useState(null);
  const [courseInfo, setCourseInfo] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadData = useCallback(async (isInitial = false) => {
    if (!courseId) return;
    if (isInitial) setLoading(true);
    try {
      // Charger tous les cours pour trouver le cours courant
      const [allCourses, allSessions] = await Promise.all([
        api.studentCourses(token).catch(() => []),
        api.studentSessions(token).catch(() => []),
      ]);

      // Trouver le cours par courseId
      const course = allCourses.find(c => c.id === courseId);
      setCourseInfo(course || null);

      // Filtrer les séances de ce cours
      const courseSessions = allSessions.filter(s => s.course_id === courseId);
      setSessions(courseSessions);
    } catch {
      setSessions([]);
    } finally {
      if (isInitial) setLoading(false);
    }
  }, [courseId, token]);

  useEffect(() => {
    loadData(true);
    // Polling silencieux en arrière-plan (sans spinner ni clignotement)
    const interval = setInterval(() => {
      loadData(false);
    }, 4000);
    return () => clearInterval(interval);
  }, [loadData]);

  if (loading) {
    return (
      <Layout title="Cours" breadcrumb="Mes Cours">
        <div className="py-20 flex flex-col items-center gap-3">
          <Loader2 size={28} className="animate-spin text-primary" />
          <p className="text-xs text-slate-400">Chargement des séances…</p>
        </div>
      </Layout>
    );
  }

  const courseName = courseInfo?.title || "Cours";
  const teacherName = courseInfo?.teacher_name;
  const className = courseInfo?.class_name;

  return (
    <Layout
      title={courseName}
      breadcrumb={`Mes Cours > ${courseName}`}
    >
      <div className="space-y-6 max-w-5xl">

        {/* Header */}
        <div className="relative overflow-hidden bg-gradient-to-r from-primary via-red-700 to-primary-dark text-white p-5 rounded-2xl shadow-md">
          {/* Motif décoratif ESPRIT — cercles en arrière-plan */}
          <div className="pointer-events-none absolute -top-8 -right-8 w-40 h-40 rounded-full bg-white/10" />
          <div className="pointer-events-none absolute -bottom-10 -left-6 w-28 h-28 rounded-full bg-white/10" />
          <div className="pointer-events-none absolute top-2 right-28 w-16 h-16 rounded-full bg-white/[0.07]" />

          <div className="relative flex items-start justify-between gap-3">
            <div>
              <div className="flex items-center gap-2 mb-2">
                <BookMarked size={16} className="text-white" />
                <span className="text-[11px] font-extrabold uppercase tracking-widest text-white/80">
                  {className || "Cours"}
                </span>
              </div>
              <h2 className="text-lg font-black">{courseName}</h2>
              {teacherName && (
                <p className="text-xs text-white/80 mt-1">
                  Prof. {teacherName}
                </p>
              )}
              {sessions !== null && (
                <p className="text-[11px] text-white/70 mt-1 flex items-center gap-1.5">
                  <Activity size={11} />
                  {sessions.length} séance{sessions.length !== 1 ? "s" : ""}
                  {" · "}
                  {sessions.filter(s => s.status === "ended").length} terminée{sessions.filter(s => s.status === "ended").length !== 1 ? "s" : ""}
                </p>
              )}
            </div>
            <Link
              to="/espace-etudiant"
              className="inline-flex items-center gap-1.5 bg-white/10 hover:bg-white/20 text-white px-3 py-2 rounded-xl text-xs font-bold transition-all shrink-0"
            >
              <ArrowLeft size={13} /> Retour
            </Link>
          </div>
          {/* Accent bar en bas du header */}
          <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-white/40 via-white/20 to-white/40 rounded-b-2xl" />
        </div>

        {/* Grille des séances */}
        {sessions === null || sessions.length === 0 ? (
          <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center space-y-3">
            <AlertCircle size={32} className="text-slate-300 mx-auto" />
            <p className="text-sm font-semibold text-slate-500">Aucune séance disponible pour ce cours.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {sessions.map((session, i) => (
              <SessionCard
                key={session.id}
                session={session}
                index={i}
                courseTitle={courseName}
                teacherName={teacherName}
                totalSessions={sessions.length}
              />
            ))}
          </div>
        )}

      </div>
    </Layout>
  );
}
