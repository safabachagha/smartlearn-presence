import React, { useCallback, useEffect, useState, useRef } from "react";
import { useSearchParams, useNavigate } from "react-router-dom";
import {
  Video, AlertTriangle, ThumbsUp, ThumbsDown, Shield, BarChart2,
  Zap, Trophy, Sparkles, FileText, Download,
  UserCheck, TrendingUp, Users, Loader2,
  UploadCloud, Square, Trash2, Send, BookOpen,
  PlusCircle, X, ChevronDown, ChevronUp, RefreshCw, Eye,
  ClipboardList,
} from "lucide-react";
import Layout from "../components/Layout";
import Card from "../components/Card";
import EngagementTimelineChart from "../components/EngagementTimelineChart";
import SessionCompareModal from "../components/SessionCompareModal";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { api, getBackendHost } from "../lib/api";

const scoreColor = (s) =>
  s >= 80 ? "#22c55e" : s >= 70 ? "#4ade80" : s >= 60 ? "#f59e0b" : s >= 40 ? "#f97316" : "#ef4444";
const scoreLabel = (s) =>
  s >= 80 ? "Excellent" : s >= 70 ? "Bon" : s >= 60 ? "Moyen" : s >= 40 ? "Faible" : "Critique";

// ─── KPI Card ─────────────────────────────────────────────────────────────────
function KpiCard({ label, value, icon: Icon, color, sub }) {
  return (
    <div className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm flex flex-col">
      <div className="flex items-center justify-between mb-2">
        <span className="text-[10px] uppercase font-extrabold tracking-wider text-slate-400">{label}</span>
        <Icon size={18} style={{ color }} />
      </div>
      <p className="text-2xl font-black text-slate-900" style={{ color }}>{value}</p>
      {sub && <p className="text-[11px] text-slate-500 font-medium mt-1">{sub}</p>}
    </div>
  );
}

// ─── Section collapsible ──────────────────────────────────────────────────────
function CollapsibleSection({ title, icon: Icon, iconColor = "text-indigo-600", children, defaultOpen = false, badge, badgeColor = "bg-indigo-100 text-indigo-700" }) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className="rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden">
      <button onClick={() => setOpen(!open)}
        className="w-full flex items-center justify-between px-5 py-4 hover:bg-slate-50 transition-colors">
        <div className="flex items-center gap-2">
          <Icon size={16} className={iconColor} />
          <span className="text-sm font-extrabold text-slate-900">{title}</span>
          {badge && <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${badgeColor}`}>{badge}</span>}
        </div>
        {open ? <ChevronUp size={16} className="text-slate-400" /> : <ChevronDown size={16} className="text-slate-400" />}
      </button>
      {open && <div className="px-5 pb-5 border-t border-slate-100">{children}</div>}
    </div>
  );
}

// ─── Nettoyer les phrases LLM ─────────────────────────────────────────────────
function cleanLLMText(text) {
  if (!text) return text;
  let cleaned = text.trim();

  // Supprimer tout paragraphe d'introduction conversationnelle
  cleaned = cleaned.replace(/^(absolument|bien\s+s[uû]r|voici|en\s+tant\s+que)[^\n]*\n+/i, "");
  cleaned = cleaned.replace(/^[^\n]*(professeur\s+universitaire|expert\s+en\s+ing[ée]nierie|r[ée]sum[ée]\s+exhaustif)[^\n]*\n+/i, "");
  cleaned = cleaned.replace(/^\s*[-—=~*]{2,}\s*\n+/m, "");

  while (/^(absolument|bien\s+s[uû]r|voici|en\s+tant\s+que|bonjour|certes)/i.test(cleaned)) {
    cleaned = cleaned.replace(/^[^\n]*\n*/, "").trim();
  }
  if (/^[-—=~*]{2,}\s*\n*/.test(cleaned)) {
    cleaned = cleaned.replace(/^[-—=~*]{2,}\s*\n*/, "").trim();
  }

  // Supprimer les conclusions conversationnelles
  cleaned = cleaned.replace(/(\n+ce\s+r[ée]sum[ée]\s+couvre[^\n]+)$/i, "");
  cleaned = cleaned.replace(/(\n+j['']esp[eè]re\s+que[^\n]+)$/i, "");
  cleaned = cleaned.replace(/(\n+n['']h[ée]sitez\s+pas[^\n]+)$/i, "");

  return cleaned.trim();
}

// ─── Rendu Markdown simplifié → HTML formaté ─────────────────────────────────
function FormattedContent({ text }) {
  if (!text) return null;
  const lines = text.split("\n");
  const elements = [];
  let key = 0;

  for (const raw of lines) {
    const line = raw.trim();
    if (!line) { elements.push(<div key={key++} className="h-2" />); continue; }

    // Titres avec **...**
    const h2match = line.match(/^\*{1,2}(.+?)\*{1,2}:?\s*$/);
    const isBullet = line.startsWith("* ") || line.startsWith("- ");
    const isNumbered = /^\d+\./.test(line);

    if (h2match && !isBullet) {
      elements.push(
        <p key={key++} className="text-[13px] font-extrabold text-indigo-700 mt-4 mb-1 flex items-center gap-1.5">
          <span className="w-1 h-4 bg-indigo-400 rounded-full inline-block" />
          {h2match[1]}
        </p>
      );
    } else if (isBullet) {
      const content = line.replace(/^\*\s+|\-\s+/, "");
      // Inline bold
      const parts = content.split(/\*\*(.+?)\*\*/g);
      elements.push(
        <div key={key++} className="flex items-start gap-2 text-[12px] text-slate-700 leading-relaxed">
          <span className="mt-1.5 w-1.5 h-1.5 rounded-full bg-indigo-400 shrink-0" />
          <span>{parts.map((p, i) => i % 2 === 1
            ? <strong key={i} className="text-slate-900 font-bold">{p}</strong>
            : p)}</span>
        </div>
      );
    } else if (isNumbered) {
      const num = line.match(/^(\d+)\./)?.[1];
      const content = line.replace(/^\d+\.\s*/, "");
      const parts = content.split(/\*\*(.+?)\*\*/g);
      elements.push(
        <div key={key++} className="flex items-start gap-2 text-[12px] text-slate-700 leading-relaxed mt-1">
          <span className="mt-0.5 w-5 h-5 rounded-full bg-indigo-100 text-indigo-700 text-[10px] font-extrabold flex items-center justify-center shrink-0">{num}</span>
          <span>{parts.map((p, i) => i % 2 === 1
            ? <strong key={i} className="text-slate-900 font-bold">{p}</strong>
            : p)}</span>
        </div>
      );
    } else {
      const parts = line.split(/\*\*(.+?)\*\*/g);
      elements.push(
        <p key={key++} className="text-[12px] text-slate-700 leading-relaxed">
          {parts.map((p, i) => i % 2 === 1
            ? <strong key={i} className="text-slate-900 font-bold">{p}</strong>
            : p)}
        </p>
      );
    }
  }
  return <div className="space-y-0.5">{elements}</div>;
}

// ─── Modal Détail Étudiant ────────────────────────────────────────────────────
function StudentDetailModal({ student, sessionId, token, onClose }) {
  const [engData, setEngData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!student || !sessionId) { setLoading(false); return; }
    const fetchData = async () => {
      try {
        const alerts = await api.getEngagementAlerts(sessionId, token).catch(() => []);
        const studentAlerts = Array.isArray(alerts)
          ? alerts.filter(a => a.student_id === student.student_id || a.student_name === student.name)
          : [];
        setEngData({ alerts: studentAlerts });
      } catch { /* silencieux */ }
      finally { setLoading(false); }
    };
    fetchData();
  }, [student, sessionId, token]);

  if (!student) return null;
  const score = student.engagement_score;

  return (
    <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-sm flex items-center justify-center p-4" onClick={onClose}>
      <div className="bg-white rounded-2xl border border-slate-200 p-6 max-w-md w-full shadow-2xl space-y-4" onClick={e => e.stopPropagation()}>
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-extrabold text-slate-900 flex items-center gap-2">
            <Users size={16} className="text-indigo-600" /> Profil étudiant
          </h3>
          <button onClick={onClose} className="p-1.5 hover:bg-slate-100 rounded-lg"><X size={16} className="text-slate-500" /></button>
        </div>
        {/* Identité */}
        <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-xl">
          {student.photo
            ? <img src={student.photo} alt={student.name} className="w-12 h-12 rounded-full object-cover" />
            : <div className="w-12 h-12 rounded-full bg-indigo-600 text-white font-bold flex items-center justify-center text-lg">{student.name?.[0]?.toUpperCase() || "?"}</div>}
          <div>
            <p className="font-bold text-slate-900">{student.name}</p>
            <p className="text-[11px] text-slate-500">{student.email || ""}</p>
            <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full mt-1 inline-block ${student.present ? "bg-emerald-100 text-emerald-700" : "bg-slate-100 text-slate-500"}`}>
              {student.present ? "✓ Présent" : "✗ Absent"}
            </span>
          </div>
        </div>
        {loading ? <div className="flex items-center justify-center py-6"><Loader2 size={20} className="animate-spin text-indigo-600" /></div> : (
          <div className="space-y-3">
            {/* Score */}
            <div className="p-3 bg-slate-50 rounded-xl">
              <p className="text-[10px] uppercase font-extrabold text-slate-400 mb-2">📊 Score d'engagement moyen (Séance)</p>
              {score !== null && score !== undefined ? (
                <>
                  <div className="flex items-center gap-2 mb-2">
                    <p className="text-2xl font-black" style={{ color: scoreColor(score) }}>{Math.round(score)}/100</p>
                    <span className="text-xs font-bold px-2 py-0.5 rounded-full" style={{ color: scoreColor(score), backgroundColor: scoreColor(score) + "20" }}>{scoreLabel(score)}</span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-200 overflow-hidden">
                    <div className="h-full rounded-full transition-all" style={{ width: `${score}%`, backgroundColor: scoreColor(score) }} />
                  </div>
                </>
              ) : <p className="text-sm text-slate-400">Aucune donnée d'engagement disponible</p>}
            </div>
            {/* Présence */}
            <div className="p-3 bg-slate-50 rounded-xl">
              <p className="text-[10px] uppercase font-extrabold text-slate-400 mb-1">👤 Présence</p>
              <p className="text-sm font-semibold text-slate-700">{student.present ? "✅ Présent à cette séance" : "❌ Absent de cette séance"}</p>
            </div>
            {/* Alertes */}
            <div className="p-3 bg-slate-50 rounded-xl">
              <p className="text-[10px] uppercase font-extrabold text-slate-400 mb-2">⚠️ Alertes d'attention</p>
              {engData?.alerts?.length > 0 ? (
                <div className="space-y-1.5">
                  {engData.alerts.map((al, i) => (
                    <div key={i} className="flex items-center justify-between text-xs bg-rose-50 border border-rose-200 rounded-lg px-2.5 py-1.5">
                      <span className="text-rose-700">Baisse d'attention prolongée</span>
                      <span className="font-bold text-rose-600">{al.average_score}%</span>
                    </div>
                  ))}
                </div>
              ) : <p className="text-xs text-emerald-600 font-semibold">✅ Aucune alerte pour cet étudiant</p>}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// ─── Résultats Quiz — soumissions des étudiants ───────────────────────────────
function QuizSubmissionsSection({ sessionId, token }) {
  const [submissions, setSubmissions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    let isMounted = true;
    const load = async (isInitial = false) => {
      if (isInitial) setLoading(true);
      try {
        const data = await api.getQuizSubmissions(sessionId, token);
        if (isMounted) setSubmissions(data || []);
      } catch { /* silencieux */ }
      finally { if (isMounted && isInitial) setLoading(false); }
    };
    load(true);
    const interval = setInterval(() => load(false), 2500);
    return () => { isMounted = false; clearInterval(interval); };
  }, [sessionId, token]);

  const scoreColor = (pct) =>
    pct >= 80 ? "#22c55e" : pct >= 60 ? "#f59e0b" : "#ef4444";

  return (
    <div className="rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden">
      {/* En-tête cliquable */}
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-center justify-between px-5 py-4 hover:bg-slate-50 transition-colors"
      >
        <div className="flex items-center gap-2">
          <ClipboardList size={16} className="text-purple-600" />
          <span className="text-sm font-extrabold text-slate-900">Résultats du Quiz</span>
          {!loading && submissions.length > 0 && (
            <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-purple-100 text-purple-700">
              {submissions.length} soumission{submissions.length > 1 ? "s" : ""}
            </span>
          )}
        </div>
        {open ? <ChevronUp size={16} className="text-slate-400" /> : <ChevronDown size={16} className="text-slate-400" />}
      </button>

      {/* Contenu collapsible */}
      {open && (
        <div className="px-5 pb-5 pt-4 border-t border-slate-100">
          {loading ? (
            <div className="flex items-center gap-2 text-xs text-slate-400 py-4">
              <Loader2 size={14} className="animate-spin" /> Chargement des résultats…
            </div>
          ) : submissions.length === 0 ? (
            <p className="text-xs text-slate-400 py-4 text-center">Aucun étudiant n'a encore soumis ce quiz.</p>
          ) : (
            <div className="overflow-x-auto -mx-1">
              <div className="min-w-[480px] space-y-2 px-1">
              {/* En-tête tableau */}
              <div className="grid grid-cols-[auto_1fr_auto_auto_auto] gap-3 px-3 py-2 text-[10px] font-extrabold uppercase tracking-wider text-slate-400">
                <span className="w-6" />
                <span>Étudiant</span>
                <span className="text-center">Score</span>
                <span className="text-center">%</span>
                <span className="text-right">Déposé le</span>
              </div>
              {submissions.map((s, i) => (
                <div key={s.id}
                  className="grid grid-cols-[auto_1fr_auto_auto_auto] gap-3 items-center px-3 py-2.5 rounded-xl border border-slate-100 bg-slate-50 text-xs">
                  <span className={`w-6 h-6 flex items-center justify-center rounded-full font-extrabold text-[11px] ${
                    i === 0 ? "bg-amber-100 text-amber-700" :
                    i === 1 ? "bg-gray-100 text-gray-600" :
                    i === 2 ? "bg-orange-100 text-orange-600" :
                    "bg-slate-100 text-slate-500"
                  }`}>
                    {i === 0 ? "🥇" : i === 1 ? "🥈" : i === 2 ? "🥉" : i + 1}
                  </span>
                  <div className="min-w-0">
                    <p className="font-bold text-slate-900 truncate">{s.student_name}</p>
                    <p className="text-[10px] text-slate-400 truncate">{s.student_email}</p>
                  </div>
                  <span className="font-bold text-slate-700 text-center">{s.score}/{s.total}</span>
                  <span className="font-extrabold text-center" style={{ color: scoreColor(s.score_pct) }}>
                    {s.score_pct}%
                  </span>
                  <div className="text-right text-[10px] text-slate-400">
                    <p>{new Date(s.submitted_at).toLocaleDateString("fr-FR")}</p>
                    <p>{new Date(s.submitted_at).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })}</p>
                  </div>
                </div>
              ))}
              <div className="mt-3 p-3 bg-indigo-50 rounded-xl border border-indigo-100 flex items-center justify-between text-xs">
                <span className="font-semibold text-indigo-700">Moyenne de la classe :</span>
                <span className="font-extrabold text-indigo-900">
                  {(submissions.reduce((acc, s) => acc + s.score_pct, 0) / submissions.length).toFixed(1)}%
                </span>
              </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// ─── Composant principal ──────────────────────────────────────────────────────
export default function TeacherDashboard() {
  const { token } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const requestedSessionId = searchParams.get("session_id");
  const isNewSessionRequest = searchParams.get("new_session") === "1";
  const defaultCourseId = searchParams.get("course_id");

  const [activeSession, setActiveSession] = useState(null);
  const [sessionDetail, setSessionDetail] = useState(null);
  const [engagementStats, setEngagementStats] = useState(null);
  const [timelineData, setTimelineData] = useState([]);
  const [alertsList, setAlertsList] = useState([]);
  const [lastUpdate, setLastUpdate] = useState(null);
  const [allClassStudents, setAllClassStudents] = useState([]);
  const [selectedStudent, setSelectedStudent] = useState(null);

  // RAG
  const [ragSummary, setRagSummary] = useState("");
  const [ragSessionSummary, setRagSessionSummary] = useState("");
  const [ragQuiz, setRagQuiz] = useState([]);
  const [ragRecommendations, setRagRecommendations] = useState("");
  const [summaryPublished, setSummaryPublished] = useState(activeSession?.summary_published || false);
  const [quizPublished, setQuizPublished] = useState(activeSession?.quiz_published || false);
  const [pdfPublished, setPdfPublished] = useState(activeSession?.pdf_published || false);
  const [ragLoading, setRagLoading] = useState({ summary: false, quiz: false, reco: false, session: false });

  useEffect(() => {
    if (activeSession) {
      setSummaryPublished(Boolean(activeSession.summary_published));
      setQuizPublished(Boolean(activeSession.quiz_published));
      setPdfPublished(Boolean(activeSession.pdf_published));
    }
  }, [activeSession]);

  // Upload
  const [uploadingPdf, setUploadingPdf] = useState(false);
  const [showCourseViewer, setShowCourseViewer] = useState(false);
  const fileInputRef = useRef(null);

  // Modal création
  const [showCreateModal, setShowCreateModal] = useState(isNewSessionRequest);
  const [newTitle, setNewTitle] = useState("");
  const [newTeamsUrl, setNewTeamsUrl] = useState("");
  const [showCompareModal, setShowCompareModal] = useState(false);
  const [recoFeedback, setRecoFeedback] = useState({});
  const [newCourseId, setNewCourseId] = useState(defaultCourseId || "");
  const [courses, setCourses] = useState([]);

  // Ouvrir le modal si new_session=1 dans l'URL (y compris navigation depuis sidebar)
  useEffect(() => {
    if (isNewSessionRequest) {
      setShowCreateModal(true);
      if (defaultCourseId) setNewCourseId(defaultCourseId);
    }
  }, [isNewSessionRequest, defaultCourseId]);

  useEffect(() => {
    api.getCourses(null, token).then(d => setCourses(d || [])).catch(() => {});
  }, [token]);

  const loadTargetSession = useCallback(async () => {
    try {
      // sessionHistory retourne maintenant { items, total, page, limit, pages }
      // On charge page 1 avec limit=50 pour trouver la session cible
      const result = await api.sessionHistory(token, 1, 50);
      const history = result?.items || result || [];
      let target = requestedSessionId
        ? history?.find(s => s.id === requestedSessionId) || null
        : null;
      if (!target) target = history?.find(s => s.status === "active") || history?.[0] || null;
      setActiveSession(target);
    } catch { setActiveSession(null); }
  }, [token, requestedSessionId]);

  useEffect(() => { loadTargetSession(); }, [loadTargetSession]);

  // Étudiants de la classe
  useEffect(() => {
    const load = async () => {
      if (!activeSession?.course_id) { setAllClassStudents([]); return; }
      try {
        const course = await api.getCourseDetail(activeSession.course_id, token).catch(() => null);
        if (course?.class_id) {
          const students = await api.getClassStudents(course.class_id, token).catch(() => []);
          setAllClassStudents(Array.isArray(students) ? students : []);
        } else setAllClassStudents([]);
      } catch { setAllClassStudents([]); }
    };
    load();
  }, [activeSession?.id, token]);

  // Polling
  const pollDashboard = useCallback(async () => {
    if (!activeSession) {
      setSessionDetail(null); setEngagementStats(null); setTimelineData([]); setAlertsList([]);
      return;
    }
    try {
      const [detail, stats, timeline, alerts] = await Promise.all([
        api.sessionDetail(activeSession.id, token).catch(() => null),
        api.getEngagementStats(activeSession.id, token).catch(() => null),
        api.getEngagementTimeline(activeSession.id, token).catch(() => []),
        api.getEngagementAlerts(activeSession.id, token).catch(() => []),
      ]);
      if (detail) setSessionDetail(detail);
      if (stats) setEngagementStats(stats);
      if (Array.isArray(timeline)) setTimelineData(timeline);
      if (Array.isArray(alerts)) setAlertsList(alerts);
      setLastUpdate(new Date());
    } catch { /* silencieux */ }
  }, [activeSession, token]);

  useEffect(() => {
    pollDashboard();
    const interval = setInterval(pollDashboard, 2500);
    return () => clearInterval(interval);
  }, [pollDashboard]);

  // Charger les artéfacts sauvegardés (résumé, quiz, recos) depuis la BDD
  const loadSavedArtifacts = useCallback(async () => {
    if (!activeSession) return;
    try {
      const saved = await api.ragSavedArtifacts(activeSession.id, token);
      if (saved) {
        if (saved.summary) setRagSummary(saved.summary);
        if (saved.recommendations) setRagRecommendations(saved.recommendations);
        if (saved.quiz) {
          try {
            const parsed = typeof saved.quiz === "string" ? JSON.parse(saved.quiz) : saved.quiz;
            setRagQuiz(Array.isArray(parsed) ? parsed : (parsed.questions || []));
          } catch { setRagQuiz([]); }
        }
      }
    } catch { /* silencieux */ }
  }, [activeSession?.id, token]);

  useEffect(() => { loadSavedArtifacts(); }, [loadSavedArtifacts]);

  // Restaurer le résumé de séance depuis localStorage au chargement
  useEffect(() => {
    if (!activeSession?.id) return;
    const saved = localStorage.getItem(`session_summary_${activeSession.id}`);
    if (saved && !ragSessionSummary) setRagSessionSummary(saved);
  }, [activeSession?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  // ── Actions ───────────────────────────────────────────────────────────────────

  const handleCreateSession = async (e) => {
    e.preventDefault();
    if (!newTitle.trim()) return;
    try {
      const created = await api.createSession(newTitle, newCourseId || null, newTeamsUrl.trim() || null, token);
      toast.success(`Séance "${created.title}" créée !`);
      setShowCreateModal(false); setNewTitle(""); setNewTeamsUrl("");
      setActiveSession(created);
      navigate(`/tableau-de-bord?session_id=${created.id}`);
    } catch (err) { toast.error(err.message || "Erreur."); }
  };

  const handleStartSession = async () => {
    if (!activeSession) return;
    try {
      const updated = await api.startSession(activeSession.id, token);
      setActiveSession(updated);
      toast.success("Séance démarrée !");
    } catch (err) { toast.error(err.message || "Erreur."); }
  };

  const handleEndSession = async () => {
    if (!activeSession) return;
    if (!window.confirm("Terminer la séance ? Un résumé automatique sera généré.")) return;
    try {
      const updated = await api.endSession(activeSession.id, token);
      setActiveSession(updated);
      toast.success("Séance terminée.");
      handleGenerateSessionSummary();
    } catch (err) { toast.error(err.message || "Erreur."); }
  };

  const handleUploadPdf = async (e) => {
    const file = e.target.files?.[0];
    if (!file || !activeSession) return;
    setUploadingPdf(true);
    try {
      const res = await api.ragIngest(activeSession.id, file, token);
      toast.success(`"${file.name}" indexé ! (${res.chunks_indexed || res.chunks_count || 0} segments)`);
      // Sauvegarder dans localStorage immédiatement (fallback)
      localStorage.setItem(`pdf_${activeSession.id}`, file.name);
      // Mettre à jour le state local directement
      setActiveSession(prev => ({ ...prev, pdf_filename: file.name }));
      // Puis recharger depuis la BDD en arrière-plan
      api.sessionHistory(token).then(history => {
        if (history) {
          const updated = history.find(s => s.id === activeSession.id);
          if (updated) setActiveSession(updated);
        }
      }).catch(() => {});
    } catch (err) { toast.error(err.message || "Échec de l'upload."); }
    finally { setUploadingPdf(false); if (fileInputRef.current) fileInputRef.current.value = ""; }
  };

  const handleDeleteRagData = async () => {
    if (!activeSession) return;
    if (!window.confirm("Supprimer le document et les données du cours ?")) return;
    try {
      await api.ragDeleteSession(activeSession.id, token);
      setRagSummary(""); setRagQuiz([]); setRagRecommendations("");
      // Nettoyer localStorage et state
      if (pdfLocalKey) localStorage.removeItem(pdfLocalKey);
      setActiveSession(prev => ({ ...prev, pdf_filename: null }));
      toast.success("Données supprimées.");
    } catch (err) { toast.error(err.message || "Erreur."); }
  };

  const handleGenerateSummary = async () => {
    if (!activeSession) return;
    setRagLoading(l => ({ ...l, summary: true }));
    try {
      const res = await api.ragSummary(activeSession.id, token);
      if (res?.summary) setRagSummary(res.summary);
      toast.success("Résumé généré !");
    } catch (err) { toast.error(err.message || "Erreur."); }
    finally { setRagLoading(l => ({ ...l, summary: false })); }
  };

  const handleGenerateSessionSummary = async () => {
    setRagLoading(l => ({ ...l, session: true }));
    try {
      const present = sessionDetail?.attendances?.length || 0;
      const total = allClassStudents.length || present;
      const score = engagementStats?.global_engagement_score ?? 0;

      // Dédupliquer les noms d'étudiants en alerte + compter leurs occurrences
      const alertCounts = alertsList.reduce((acc, a) => {
        const name = a.student_name || "Étudiant";
        acc[name] = (acc[name] || 0) + 1;
        return acc;
      }, {});
      const alertSummaryText = Object.entries(alertCounts)
        .map(([name, count]) => count > 1 ? `${name} (×${count})` : name)
        .join(", ");

      const summary = `✅ Séance terminée le ${new Date().toLocaleDateString("fr-FR")} à ${new Date().toLocaleTimeString("fr-FR")}\n👥 Présents : ${present} / ${total} (${total > 0 ? Math.round(present / total * 100) : 0}%)\n📊 Engagement moyen : ${score.toFixed(1)} / 100 — ${scoreLabel(score)}\n⚠️ Alertes : ${alertsList.length}${alertsList.length > 0 ? ` (${alertSummaryText})` : ""}`;
      setRagSessionSummary(summary);
      // Persister dans localStorage pour survivre au refresh
      if (activeSession?.id) localStorage.setItem(`session_summary_${activeSession.id}`, summary);
    } finally { setRagLoading(l => ({ ...l, session: false })); }
  };

  const handleGenerateQuiz = async () => {
    if (!activeSession) return;
    setRagLoading(l => ({ ...l, quiz: true }));
    try {
      const res = await api.ragQuiz(activeSession.id, 10, token);
      if (res?.questions) setRagQuiz(res.questions);
      toast.success(`Quiz de ${res?.questions?.length || 10} questions généré !`);
    } catch (err) { toast.error(err.message || "Erreur."); }
    finally { setRagLoading(l => ({ ...l, quiz: false })); }
  };

  const handleGenerateReco = async () => {
    if (!activeSession) return;
    setRagLoading(l => ({ ...l, reco: true }));
    setRecoFeedback({}); // Réinitialiser le feedback quand on régénère
    try {
      const presence = engagementStats?.presence_rate ?? 90;
      const score = engagementStats?.global_engagement_score ?? 65;
      const drops = alertsList.map(a => a.period_start || "Décrochage");
      const res = await api.ragRecommendations(activeSession.id, { presence, score, drop_periods: drops }, token);
      if (res?.recommendations) setRagRecommendations(res.recommendations);
      toast.success("Recommandations générées !");
    } catch (err) { toast.error(err.message || "Erreur."); }
    finally { setRagLoading(l => ({ ...l, reco: false })); }
  };

  // ── Données dérivées ─────────────────────────────────────────────────────────
  const attendees = sessionDetail?.attendances || [];
  const globalScore = engagementStats?.global_engagement_score ?? 0;
  const presenceRate = allClassStudents.length > 0
    ? Math.round((attendees.length / allClassStudents.length) * 100)
    : (attendees.length > 0 ? 100 : 0);
  const isEnded = activeSession?.status === "ended";
  const isActive = activeSession?.status === "active";

  // PDF : BDD en priorité, sinon localStorage comme fallback
  const pdfLocalKey = activeSession ? `pdf_${activeSession.id}` : null;
  const pdfFileName = activeSession?.pdf_filename
    || (pdfLocalKey ? localStorage.getItem(pdfLocalKey) : null)
    || null;

  const attendeeIds = new Set(attendees.map(a => a.student_id || a.student?.id || a.id));
  const studentScoresFromStats = engagementStats?.student_scores || [];
  const scoreMap = new Map(studentScoresFromStats.map(s => [s.student_id, s.score]));
  const streamingMap = new Map(studentScoresFromStats.map(s => [s.student_id, s.is_streaming]));
  const lastSeenMap = new Map(studentScoresFromStats.map(s => [s.student_id, s.last_seen_seconds]));

  const fullStudentList = allClassStudents.length > 0
    ? allClassStudents.map(s => {
        const att = attendees.find(a => (a.student_id || a.student?.id || a.id) === s.id);
        const bddScore = scoreMap.get(s.id) ?? att?.engagement_score ?? null;
        const isPresent = attendeeIds.has(s.id);
        const isStreaming = streamingMap.get(s.id) ?? false;
        const lastSeen = lastSeenMap.get(s.id) ?? null;
        // Pointage manuel : présent mais recognition_score est null
        const isManual = isPresent && att && (att.recognition_score === null || att.recognition_score === undefined);
        // Photo issue de la reconnaissance faciale (snapshot ou avatar) si validé par IA
        const rawPhoto = (isPresent && !isManual && att)
          ? (att.student?.photo_url || att.snapshot_url || s.photo_url)
          : null;
        const photo = rawPhoto ? (rawPhoto.startsWith("http") ? rawPhoto : `${getBackendHost()}${rawPhoto}`) : null;
        return {
          id: s.id,
          student_id: s.id,
          name: s.full_name || s.email || "Étudiant",
          email: s.email,
          photo: photo,
          present: isPresent,
          isManual: isManual,
          isStreaming: isStreaming,
          lastSeen: lastSeen,
          engagement_score: bddScore
        };
      })
    : attendees.map(a => {
        const isManual = a.recognition_score === null || a.recognition_score === undefined;
        const rawPhoto = !isManual ? (a.student?.photo_url || a.snapshot_url || a.photo_url) : null;
        const photo = rawPhoto ? (rawPhoto.startsWith("http") ? rawPhoto : `${getBackendHost()}${rawPhoto}`) : null;
        return {
          id: a.id,
          student_id: a.student_id || a.student?.id || a.id,
          name: a.student?.full_name || a.full_name || a.student?.email || "Étudiant",
          email: a.student?.email || a.email,
          photo: photo,
          present: true,
          isManual: isManual,
          engagement_score: scoreMap.get(a.student_id || a.student?.id) ?? a.engagement_score ?? null,
        };
      });

  // Classement : depuis engagementStats.student_scores (BDD) en priorité
  const rankedStudents = studentScoresFromStats.length > 0
    ? studentScoresFromStats.map(s => ({
        id: s.student_id,
        name: s.name,
        engagement_score: s.score,
        present: true,
        photo: null,
      }))
    : [...fullStudentList]
        .filter(s => s.present && s.engagement_score !== null)
        .sort((a, b) => (b.engagement_score || 0) - (a.engagement_score || 0));
  const bestStudent = rankedStudents[0] || null;

  return (
    <Layout title="Tableau de Bord Enseignant" breadcrumb="Espace Enseignant > Vue Séance">
      <div className="space-y-5">

        {/* ── Barre d'actions ──────────────────────────────────────────────────── */}
        <div className="relative overflow-hidden bg-gradient-to-r from-primary via-red-700 to-primary-dark text-white p-4 sm:p-5 rounded-2xl shadow-md flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          {/* Motif décoratif ESPRIT */}
          <div className="pointer-events-none absolute -top-8 -right-8 w-40 h-40 rounded-full bg-white/10" />
          <div className="pointer-events-none absolute -bottom-10 -left-6 w-28 h-28 rounded-full bg-white/10" />
          <div className="pointer-events-none absolute top-2 right-36 w-16 h-16 rounded-full bg-white/[0.07]" />
          {/* Accent bar en bas */}
          <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-white/40 via-white/20 to-white/40 rounded-b-2xl" />

          <div className="relative">
            <div className="flex items-center gap-2 flex-wrap">
              <h2 className="text-base font-extrabold text-white">
                {activeSession ? activeSession.title : "Aucune séance sélectionnée"}
              </h2>
              {activeSession && (
                <span className={`text-[10px] font-extrabold px-2.5 py-0.5 rounded-full ${
                  isActive ? "bg-emerald-500/30 text-white animate-pulse"
                  : isEnded ? "bg-white/20 text-white" : "bg-amber-500/20 text-amber-200"
                }`}>
                  {isActive ? "● EN DIRECT" : isEnded ? "✓ TERMINÉE" : "⏳ EN ATTENTE"}
                </span>
              )}
            </div>
            <p className="text-xs text-white/70 mt-0.5 truncate max-w-[320px] sm:max-w-none">
              {activeSession
                ? `${attendees.length} présent(s)${allClassStudents.length > 0 ? ` / ${allClassStudents.length} inscrits` : ""}${lastUpdate ? ` · ${lastUpdate.toLocaleTimeString("fr-FR")}` : ""}`
                : "Sélectionnez une séance dans la sidebar."}
            </p>
          </div>
          <div className="relative flex flex-wrap items-center gap-2">
            {activeSession?.teams_url && (
              <a href={activeSession.teams_url} target="_blank" rel="noopener noreferrer"
                title="Lancer / Ouvrir la réunion Microsoft Teams"
                className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-[#5B5FC7] hover:bg-[#4b4fae] text-white border border-white/25 rounded-xl text-xs font-extrabold transition-all shadow-md">
                <Video size={14} /> Ouvrir la réunion Teams
              </a>
            )}
            <button onClick={() => setShowCompareModal(true)}
              title="Comparer les statistiques de plusieurs séances"
              className="inline-flex items-center gap-1.5 px-3 py-2 bg-indigo-500/30 hover:bg-indigo-500/50 text-white border border-indigo-400/30 rounded-xl text-xs font-bold transition-all shadow-sm">
              <BarChart2 size={14} /> Comparer des séances
            </button>
            <button onClick={() => setShowCreateModal(true)}
              className="inline-flex items-center gap-1.5 px-3 py-2 bg-white/15 hover:bg-white/25 text-white border border-white/20 rounded-xl text-xs font-bold transition-all shadow-sm">
              <PlusCircle size={14} /> Nouvelle Séance
            </button>
            {activeSession?.status === "pending" && (
              <button onClick={handleStartSession}
                className="inline-flex items-center gap-1.5 px-3 py-2 bg-emerald-500/30 hover:bg-emerald-500/50 text-white border border-emerald-400/30 rounded-xl text-xs font-bold transition-all shadow-sm">
                Lancer la séance
              </button>
            )}
            {isActive && (
              <button onClick={handleEndSession}
                className="inline-flex items-center gap-1.5 px-3 py-2 bg-white/15 hover:bg-white/25 text-white border border-white/20 rounded-xl text-xs font-bold transition-all shadow-sm">
                <Square size={14} /> Terminer la séance
              </button>
            )}
          </div>
        </div>

        {/* ── Upload PDF ───────────────────────────────────────────────────────── */}
        {activeSession && (
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm px-5 py-4 flex items-center justify-between flex-wrap gap-3">
            <div className="flex items-center gap-3">
              <div className={`w-9 h-9 rounded-xl flex items-center justify-center ${pdfFileName ? "bg-emerald-50" : "bg-slate-100"}`}>
                <FileText size={17} className={pdfFileName ? "text-emerald-600" : "text-slate-400"} />
              </div>
              <div>
                <p className="text-xs font-extrabold text-slate-700">Support de cours</p>
                <p className="text-[11px]">
                  {pdfFileName
                    ? <span className="text-emerald-600 font-semibold">📎 {pdfFileName}</span>
                    : <span className="text-slate-400">Aucun document importé</span>}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              {pdfFileName && (
                <button onClick={async () => {
                  const nextState = !pdfPublished;
                  try {
                    await api.publishArtifacts(activeSession.id, { pdf_published: nextState }, token);
                    setPdfPublished(nextState);
                    toast.success(nextState ? "Support de cours publié aux étudiants !" : "Support de cours masqué aux étudiants.");
                  } catch (err) { toast.error(err.message || "Erreur de publication."); }
                }}
                  className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-bold transition-all ${pdfPublished ? "bg-emerald-100 text-emerald-800 border border-emerald-300" : "bg-emerald-600 text-white hover:bg-emerald-700"}`}>
                  <Send size={13} /> {pdfPublished ? "✓ Publié aux étudiants" : "Publier aux étudiants"}
                </button>
              )}
              <input type="file" accept=".pdf,.pptx,.docx" ref={fileInputRef} onChange={handleUploadPdf} className="hidden" />
              <button onClick={() => fileInputRef.current?.click()} disabled={uploadingPdf}
                className="inline-flex items-center gap-1.5 px-3 py-2 border border-indigo-200 bg-indigo-50 hover:bg-indigo-100 text-indigo-700 rounded-xl text-xs font-bold disabled:opacity-50">
                {uploadingPdf ? <Loader2 size={13} className="animate-spin" /> : <UploadCloud size={13} />}
                {pdfFileName ? "Remplacer" : "Importer (PDF / PPTX)"}
              </button>
              {pdfFileName && (
                <button onClick={handleDeleteRagData}
                  className="p-2 border border-slate-200 bg-white hover:bg-rose-50 text-slate-400 hover:text-rose-600 rounded-xl transition-colors" title="Supprimer">
                  <Trash2 size={14} />
                </button>
              )}
            </div>
          </div>
        )}

        {/* ── Engagement de la séance (collapsible) ────────────────────────────── */}
        <CollapsibleSection title="Engagement de la séance" icon={BarChart2}
          defaultOpen={false}>
          <div className="pt-4 space-y-4">
            {/* 4 KPIs */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
              <KpiCard label="Taux de présence" value={`${presenceRate}%`}
                icon={UserCheck} color={presenceRate >= 70 ? "#22c55e" : "#f59e0b"}
                sub={`${attendees.length} / ${allClassStudents.length || attendees.length} étudiants`} />
              <KpiCard label="Engagement moyen" value={engagementStats ? `${globalScore.toFixed(1)} / 100` : "—"}
                icon={Zap} color={engagementStats ? scoreColor(globalScore) : "#94a3b8"}
                sub={engagementStats ? scoreLabel(globalScore) : "Aucune donnée"} />
              <KpiCard label="Meilleur score"
                value={bestStudent ? `${Math.round(bestStudent.engagement_score)}%` : "—"}
                icon={Trophy} color="#f59e0b"
                sub={bestStudent?.name?.split(" ")[0] || "—"} />
              <KpiCard label="Alertes d'attention" value={alertsList.length}
                icon={AlertTriangle} color={alertsList.length > 0 ? "#ef4444" : "#94a3b8"}
                sub={alertsList.length > 0 ? "Décrochages détectés" : "Aucun décrochage"} />
            </div>
            {/* Courbe temporelle */}
            <div>
              <p className="text-xs font-extrabold text-slate-500 mb-2 flex items-center gap-1.5">
                <TrendingUp size={13} className="text-indigo-500" /> Courbe temporelle de l'engagement
              </p>
              <EngagementTimelineChart data={timelineData} height={240} isSessionActive={isActive} />
            </div>
          </div>
        </CollapsibleSection>

        {/* ── Étudiants & Classement (collapsible séparé) ──────────────────────── */}
        <CollapsibleSection title={`Étudiants (${fullStudentList.length})`} icon={Users}
          defaultOpen={false} badge={attendees.length > 0 ? `${attendees.length} présents` : undefined}
          badgeColor="bg-emerald-100 text-emerald-700">
          <div className="pt-4 grid grid-cols-1 lg:grid-cols-[1fr_1fr] gap-5">

            {/* Liste étudiants — cliquable */}
            <div>
              <p className="text-xs font-bold text-slate-500 mb-2">Liste de la classe</p>
              {fullStudentList.length === 0 ? (
                <p className="text-xs text-slate-400 py-4 text-center">Aucun étudiant inscrit.</p>
              ) : (
                <div className="space-y-1.5 max-h-[320px] overflow-y-auto pr-1">
                  {[...fullStudentList].sort((a, b) => (b.present ? 1 : 0) - (a.present ? 1 : 0)).map((s, i) => (
                    <button key={s.id || i} onClick={() => setSelectedStudent(s)}
                      className="w-full p-2.5 rounded-xl border transition-all text-left flex items-center gap-2.5 hover:shadow-sm hover:border-indigo-200 group"
                      style={{ borderColor: s.present ? "#e0f2fe" : "#f1f5f9", backgroundColor: s.present ? "#f0f9ff" : "#f8fafc" }}>
                      {s.photo ? (
                        <img
                          src={s.photo}
                          alt={s.name}
                          className="w-8 h-8 rounded-full object-cover shrink-0 border border-emerald-300 shadow-sm"
                          onError={(e) => {
                            e.currentTarget.style.display = "none";
                            if (e.currentTarget.nextElementSibling) {
                              e.currentTarget.nextElementSibling.style.display = "flex";
                            }
                          }}
                        />
                      ) : null}
                      <div
                        className="w-8 h-8 rounded-full shrink-0 font-bold text-[11px] flex items-center justify-center shadow-sm"
                        style={{
                          display: s.photo ? "none" : "flex",
                          backgroundColor: s.present ? (s.isManual ? "#6366f1" : "#059669") : "#94a3b8",
                          color: "white"
                        }}
                      >
                        {s.name?.[0]?.toUpperCase() || "?"}
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between gap-1.5">
                          <div className="flex items-center gap-1.5 min-w-0">
                            <p className="text-xs font-bold text-slate-900 truncate">{s.name}</p>
                            {s.present ? (
                              activeSession?.status === "active" ? (
                                s.isStreaming ? (
                                  <span className="text-[9px] font-extrabold px-1.5 py-0.5 rounded-full bg-emerald-100 text-emerald-700 shrink-0 flex items-center gap-1">
                                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse inline-block" />
                                    En direct
                                  </span>
                                ) : (
                                  <span className="text-[9px] font-extrabold px-1.5 py-0.5 rounded-full bg-amber-100 text-amber-700 shrink-0">
                                    ⚠️ Caméra coupée
                                  </span>
                                )
                              ) : (
                                <span className="text-[9px] font-extrabold px-1.5 py-0.5 rounded-full bg-emerald-100 text-emerald-700 shrink-0">
                                  ✓ Présent
                                </span>
                              )
                            ) : (
                              <span className="text-[9px] font-extrabold px-1.5 py-0.5 rounded-full bg-slate-200 text-slate-500 shrink-0">
                                ✗ Absent
                              </span>
                            )}
                          </div>
                          {!s.present && activeSession?.id && (
                            <button
                              type="button"
                              onClick={async (e) => {
                                e.stopPropagation();
                                const studentEmail = s.email;
                                if (!studentEmail) {
                                  toast.error("Email de l'étudiant introuvable.");
                                  return;
                                }
                                try {
                                  await api.manualAttend(activeSession.id, studentEmail, token);
                                  toast.success(`Présence de ${s.name} validée manuellement !`);
                                  pollDashboard();
                                } catch (err) {
                                  toast.error(err.message || "Erreur lors du pointage manuel.");
                                }
                              }}
                              className="inline-flex items-center gap-1 px-2.5 py-1 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-[10px] font-bold transition-all shadow-sm shrink-0"
                              title="Valider manuellement la présence (ex: problème caméra/réseau)"
                            >
                              <UserCheck size={11} /> + Pointer
                            </button>
                          )}
                        </div>
                        {s.engagement_score !== null && s.present && (
                          <div className="flex items-center gap-1.5 mt-0.5">
                            <div className="flex-1 h-1 rounded-full bg-slate-200 overflow-hidden">
                              <div className="h-full rounded-full" style={{ width: `${s.engagement_score}%`, backgroundColor: scoreColor(s.engagement_score) }} />
                            </div>
                            <span className="text-[10px] font-bold shrink-0" style={{ color: scoreColor(s.engagement_score) }}>{Math.round(s.engagement_score)}%</span>
                          </div>
                        )}
                      </div>
                      <Eye size={13} className="text-slate-300 group-hover:text-indigo-500 shrink-0" />
                    </button>
                  ))}
                </div>
              )}
            </div>

            {/* Classement par engagement */}
            <div>
              <p className="text-xs font-bold text-slate-500 mb-2 flex items-center gap-1.5">
                <Trophy size={13} className="text-amber-500" /> Classement de la classe
              </p>
              {rankedStudents.length === 0 ? (
                <p className="text-xs text-slate-400 py-4 text-center">Aucune donnée d'engagement disponible.</p>
              ) : (
                <div className="space-y-2">
                  {/* Badge niveau moyen */}
                  <div className="flex items-center gap-2 rounded-lg px-3 py-2 border"
                    style={{ borderColor: scoreColor(globalScore) + "40", backgroundColor: scoreColor(globalScore) + "10" }}>
                    <Zap size={13} style={{ color: scoreColor(globalScore) }} />
                    <span className="text-[12px] font-bold" style={{ color: scoreColor(globalScore) }}>
                      Niveau moyen : {scoreLabel(globalScore)}
                    </span>
                  </div>
                  {rankedStudents.map((s, i) => (
                    <div key={s.id || i} className="flex items-center gap-3">
                      <span className={`flex h-7 w-7 items-center justify-center rounded-full text-[12px] font-extrabold shrink-0 ${
                        i === 0 ? "bg-amber-100 text-amber-700" : i === 1 ? "bg-gray-100 text-gray-600" : i === 2 ? "bg-orange-100 text-orange-600" : "bg-indigo-50 text-indigo-500"
                      }`}>
                        {i === 0 ? "🥇" : i === 1 ? "🥈" : i === 2 ? "🥉" : i + 1}
                      </span>
                      <span className="flex-1 text-[13px] font-medium text-slate-900 truncate">{s.name}</span>
                      <div className="flex items-center gap-2">
                        <div className="w-16 h-1.5 rounded-full bg-gray-100 overflow-hidden">
                          <div className="h-full rounded-full transition-all"
                            style={{ width: `${s.engagement_score}%`, backgroundColor: scoreColor(s.engagement_score) }} />
                        </div>
                        <span className="text-[13px] font-bold w-10 text-right" style={{ color: scoreColor(s.engagement_score) }}>
                          {Math.round(s.engagement_score)}%
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

          </div>
        </CollapsibleSection>

        {/* ── Alertes (collapsible, visible seulement si alertes) ─────────────── */}
        {alertsList.length > 0 && (
          <CollapsibleSection title="Alertes d'attention" icon={AlertTriangle}
            iconColor="text-rose-500" defaultOpen={false}
            badge={`${alertsList.length} alerte(s)`} badgeColor="bg-rose-100 text-rose-700">
            <div className="pt-4 space-y-2">
              {alertsList.map((al, i) => (
                <div key={al.id || i} className="p-3 bg-rose-50 border border-rose-200 rounded-xl flex items-center justify-between text-xs">
                  <div>
                    <span className="font-bold text-rose-950">{al.student_name || "Étudiant"}</span>
                    <p className="text-[11px] text-rose-700 mt-0.5">Baisse d'attention prolongée ({al.period_start || "Durée > 5 min"})</p>
                  </div>
                  <span className="font-black text-rose-600 bg-white px-3 py-1 rounded-lg border border-rose-200">{al.average_score}%</span>
                </div>
              ))}
            </div>
          </CollapsibleSection>
        )}

        {/* ── Résumé de séance (visible après fin) ───────────────── */}
        {isEnded && (
          <CollapsibleSection title="Résumé de la séance" icon={ClipboardList}
            iconColor="text-emerald-600" defaultOpen={false}
            badgeColor="bg-emerald-100 text-emerald-700" badge="Séance terminée">
            <div className="pt-4">
              {ragSessionSummary ? (
                <>
                  <div className="p-4 bg-emerald-50 rounded-xl border border-emerald-200 text-xs text-emerald-800 leading-relaxed whitespace-pre-wrap font-medium">
                    {ragSessionSummary}
                  </div>
                  <button
                    onClick={() => {
                      if (activeSession?.id) localStorage.removeItem(`session_summary_${activeSession.id}`);
                      setRagSessionSummary("");
                      setTimeout(() => handleGenerateSessionSummary(), 50);
                    }}
                    className="mt-2 text-[11px] text-slate-400 hover:text-slate-600 underline transition-colors">
                    Régénérer
                  </button>
                </>
              ) : (
                <div className="flex flex-col gap-3">
                  <p className="text-xs text-slate-500">Le résumé de séance n'a pas encore été généré.</p>
                  <button
                    onClick={handleGenerateSessionSummary}
                    disabled={ragLoading.session}
                    className="self-start inline-flex items-center gap-1.5 px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-bold disabled:opacity-50"
                  >
                    {ragLoading.session ? <Loader2 size={13} className="animate-spin" /> : <ClipboardList size={13} />}
                    Générer le résumé de séance
                  </button>
                </div>
              )}
            </div>
          </CollapsibleSection>
        )}

        {/* ── Résumé du cours (collapsible) ─────────────────────────────────────── */}
        <CollapsibleSection title="Résumé du cours" icon={BookOpen}
          badge={ragSummary ? "Généré" : undefined} defaultOpen={false}>
          <div className="pt-4 space-y-3">
            {!ragSummary ? (
              <div className="flex items-center justify-between flex-wrap gap-2">
                <p className="text-xs text-slate-500">{pdfFileName ? `Document : ${pdfFileName}` : "Importez un document pour générer le résumé"}</p>
                <button onClick={handleGenerateSummary} disabled={ragLoading.summary || !activeSession}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-xs font-bold disabled:opacity-50">
                  {ragLoading.summary ? <Loader2 size={13} className="animate-spin" /> : <BookOpen size={13} />}
                  Générer le résumé
                </button>
              </div>
            ) : (
              <>
                <div className="flex items-center justify-between flex-wrap gap-2">
                  <p className="text-xs text-slate-500">{pdfFileName ? `📎 ${pdfFileName}` : "Résumé disponible"}</p>
                  <button onClick={async () => {
                    const nextState = !summaryPublished;
                    try {
                      await api.publishArtifacts(activeSession.id, { summary_published: nextState }, token);
                      setSummaryPublished(nextState);
                      toast.success(nextState ? "Résumé publié aux étudiants !" : "Résumé masqué aux étudiants.");
                    } catch (err) { toast.error(err.message || "Erreur."); }
                  }}
                    className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${summaryPublished ? "bg-emerald-100 text-emerald-800 border border-emerald-300" : "bg-emerald-600 text-white hover:bg-emerald-700"}`}>
                    <Send size={13} /> {summaryPublished ? "✓ Publié aux étudiants" : "Publier aux étudiants"}
                  </button>
                </div>
                {/* Résumé formaté — sans étoiles brutes */}
                <div className="p-4 bg-slate-50 rounded-xl border border-slate-200">
                  <FormattedContent text={cleanLLMText(ragSummary)} />
                </div>
              </>
            )}
          </div>
        </CollapsibleSection>

        {/* ── Quiz (collapsible) ────────────────────────────────────────────── */}
        <CollapsibleSection title="Quiz" icon={Sparkles}
          badge={ragQuiz.length > 0 ? `${ragQuiz.length} questions` : undefined} defaultOpen={false}>
          <div className="pt-4 space-y-4">
            {!ragQuiz.length ? (
              <div className="flex items-center justify-between flex-wrap gap-2">
                <p className="text-xs text-slate-500">Couvre l'ensemble du cours — 10 questions générées automatiquement</p>
                <button onClick={handleGenerateQuiz} disabled={ragLoading.quiz || !activeSession}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-purple-600 hover:bg-purple-700 text-white rounded-lg text-xs font-bold disabled:opacity-50">
                  {ragLoading.quiz ? <Loader2 size={13} className="animate-spin" /> : <Sparkles size={13} />}
                  Générer le quiz
                </button>
              </div>
            ) : (
              <>
                <div className="flex items-center justify-between flex-wrap gap-2">
                  <p className="text-xs text-slate-500">{ragQuiz.length} questions couvrant le cours</p>
                  <button onClick={async () => {
                    const nextState = !quizPublished;
                    try {
                      await api.publishArtifacts(activeSession.id, { quiz_published: nextState }, token);
                      setQuizPublished(nextState);
                      toast.success(nextState ? "Quiz publié aux étudiants !" : "Quiz masqué aux étudiants.");
                    } catch (err) { toast.error(err.message || "Erreur."); }
                  }}
                    className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${quizPublished ? "bg-emerald-100 text-emerald-800 border border-emerald-300" : "bg-emerald-600 text-white hover:bg-emerald-700"}`}>
                    <Send size={13} /> {quizPublished ? "✓ Publié aux étudiants" : "Publier aux étudiants"}
                  </button>
                </div>
                <div className="space-y-3">
                  {ragQuiz.map((q, idx) => (
                    <div key={idx} className="p-3.5 bg-slate-50 rounded-xl border border-slate-200 text-xs space-y-2">
                      <p className="font-bold text-slate-900">{idx + 1}. {q.question}</p>
                      <ul className="space-y-1">
                        {(q.options || []).map((opt, oIdx) => (
                          <li key={oIdx} className={`px-2.5 py-1.5 rounded-lg text-[11px] ${oIdx === q.correct_index ? "bg-emerald-100 text-emerald-900 font-bold border border-emerald-200" : "bg-white text-slate-700 border border-slate-100"}`}>
                            {oIdx === q.correct_index ? "✓ " : ""}{opt}
                          </li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              </>
            )}
          </div>
        </CollapsibleSection>

        {/* ── Résultats du Quiz — soumissions étudiants ────────────────────────── */}
        {activeSession && quizPublished && (
          <QuizSubmissionsSection sessionId={activeSession.id} token={token} />
        )}

        {/* ── Recommandations pédagogiques (collapsible) ───────────────────────── */}
        {(() => {
          // Couleurs des cartes selon l'index (rouge, jaune, vert, bleu...)
          const CARD_THEMES = [
            { bg: "bg-red-50",    border: "border-red-200",    header: "bg-red-100",    title: "text-red-800",    dot: "bg-red-400"    },
            { bg: "bg-amber-50",  border: "border-amber-200",  header: "bg-amber-100",  title: "text-amber-800",  dot: "bg-amber-400"  },
            { bg: "bg-emerald-50",border: "border-emerald-200",header: "bg-emerald-100",title: "text-emerald-800",dot: "bg-emerald-400" },
            { bg: "bg-blue-50",   border: "border-blue-200",   header: "bg-blue-100",   title: "text-blue-800",   dot: "bg-blue-400"   },
            { bg: "bg-purple-50", border: "border-purple-200", header: "bg-purple-100", title: "text-purple-800", dot: "bg-purple-400"  },
          ];

          const parseRecos = (text) => {
            if (!text) return [];
            const cleaned = cleanLLMText(text);
            const lines = cleaned.split("\n");
            const blocks = [];
            let current = null;
            for (const raw of lines) {
              const line = raw.trim();
              if (!line) { if (current) current.body.push(raw); continue; }
              const isTitleLine =
                /\*\*[^*]{3,}\*\*/.test(line) &&
                !line.startsWith("* ") &&
                !line.startsWith("- ") &&
                line.replace(/[🎯⚡💡🔥✨📌🧠👁️🎓]/g, "").trim().length < 120;
              if (isTitleLine) {
                if (current) blocks.push(current);
                const cleanTitle = line
                  .replace(/[\p{Emoji_Presentation}\p{Extended_Pictographic}]/gu, "")
                  .replace(/\*\*/g, "")
                  .replace(/:$/, "")
                  .trim();
                const emojiMatch = line.match(/^[🎯⚡💡🔥✨📌🧠👁️🎓]/);
                current = { title: cleanTitle, emoji: emojiMatch ? emojiMatch[0] : null, body: [] };
              } else if (current) {
                current.body.push(raw);
              }
            }
            if (current) blocks.push(current);
            if (blocks.length === 0 && cleaned.trim()) return [{ title: null, emoji: null, body: cleaned.split("\n") }];
            return blocks;
          };

          const recoBlocks = parseRecos(ragRecommendations);

          // Phrase d'intro : première ligne non-titre non-bullet
          const introLine = (() => {
            if (!ragRecommendations) return null;
            const cleaned = cleanLLMText(ragRecommendations);
            const first = cleaned.split("\n").find(l => {
              const t = l.trim();
              return t && !t.startsWith("* ") && !t.startsWith("- ") && !/\*\*/.test(t) && t.length > 20;
            });
            return first?.trim() || null;
          })();

          return (
            <CollapsibleSection title="Recommandations pédagogiques" icon={Trophy}
              badge={recoBlocks.length > 0 ? `${recoBlocks.length} recommandation${recoBlocks.length > 1 ? "s" : ""}` : undefined}
              badgeColor="bg-indigo-100 text-indigo-700"
              defaultOpen={false}>
              <div className="pt-4 space-y-4">

                {/* Ligne du bouton seule, sans le texte inutile */}
                <div className="flex justify-end">
                  <button onClick={handleGenerateReco} disabled={ragLoading.reco || !activeSession}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-xs font-bold disabled:opacity-50 transition-colors">
                    {ragLoading.reco ? <Loader2 size={13} className="animate-spin" /> : <RefreshCw size={13} />}
                    {ragRecommendations ? "Actualiser" : "Générer les recommandations"}
                  </button>
                </div>

                {ragRecommendations ? (
                  <div className="space-y-3">
                    {/* Phrase d'intro de l'IA */}
                    {introLine && recoBlocks.length > 0 && (
                      <div className="flex items-start gap-2.5 p-3.5 rounded-xl bg-slate-50 border border-slate-200">
                        <span className="text-base mt-0.5">💬</span>
                        <p className="text-[12px] text-slate-700 leading-relaxed font-medium">{introLine}</p>
                      </div>
                    )}

                    {/* Cartes colorées par recommandation */}
                    {recoBlocks.map((block, idx) => {
                      const theme = CARD_THEMES[idx % CARD_THEMES.length];
                      return (
                        <div key={idx} className={`rounded-xl border ${theme.border} ${theme.bg} overflow-hidden`}>
                          {/* En-tête coloré */}
                          {block.title && (
                            <div className={`flex items-center gap-2.5 px-4 py-3 ${theme.header} border-b ${theme.border}`}>
                              <span className={`w-2 h-2 rounded-full shrink-0 ${theme.dot}`} />
                              <p className={`text-[13px] font-extrabold ${theme.title}`}>{block.title}</p>
                            </div>
                          )}
                          {/* Corps */}
                          <div className="px-4 py-3">
                            <FormattedContent text={block.body.join("\n")} />
                          </div>
                          {/* Footer feedback */}
                          <div className={`flex items-center justify-end gap-2 px-4 py-2.5 border-t ${theme.border} bg-white/50`}>
                            {recoFeedback[idx] == null ? (
                              <>
                                <button
                                  onClick={async () => {
                                    const recoText = (block.title ? `${block.title}\n` : "") + block.body.join("\n");
                                    try {
                                      await api.sendRecommendationFeedback(activeSession.id, recoText, true, token);
                                      setRecoFeedback(prev => ({ ...prev, [idx]: "positive" }));
                                      toast.success("👍 Bonne pratique enregistrée !");
                                    } catch { toast.error("Erreur feedback."); }
                                  }}
                                  className="inline-flex items-center gap-1 px-3 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white transition-colors text-[11px] font-bold shadow-sm"
                                >
                                  <ThumbsUp size={11} /> Utile
                                </button>
                                <button
                                  onClick={async () => {
                                    const recoText = (block.title ? `${block.title}\n` : "") + block.body.join("\n");
                                    try {
                                      await api.sendRecommendationFeedback(activeSession.id, recoText, false, token);
                                      setRecoFeedback(prev => ({ ...prev, [idx]: "negative" }));
                                      toast.success("Feedback enregistré.");
                                    } catch { toast.error("Erreur feedback."); }
                                  }}
                                  className="inline-flex items-center gap-1 px-3 py-1 rounded-lg bg-white border border-slate-300 text-slate-500 hover:bg-slate-100 transition-colors text-[11px] font-bold"
                                >
                                  <ThumbsDown size={11} /> Pas utile
                                </button>
                              </>
                            ) : (
                              <span className={`text-[11px] font-semibold ${recoFeedback[idx] === "positive" ? "text-emerald-600" : "text-slate-400"}`}>
                                {recoFeedback[idx] === "positive" ? "✅ Bonne pratique enregistrée" : "✓ Feedback enregistré"}
                              </span>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                ) : (
                  <div className="flex flex-col items-center gap-2 py-8 text-center">
                    <Trophy size={28} className="text-slate-300" />
                    <p className="text-xs text-slate-400 font-medium">Générez les recommandations pour analyser les données de la séance.</p>
                  </div>
                )}
              </div>
            </CollapsibleSection>
          );
        })()}

        {/* ── Modals ───────────────────────────────────────────────────────────── */}
        {showCreateModal && (
          <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl border border-slate-200 p-6 max-w-md w-full shadow-2xl space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-extrabold text-slate-900 flex items-center gap-2">
                  <PlusCircle size={18} className="text-primary" /> Nouvelle séance
                </h3>
                <button onClick={() => setShowCreateModal(false)} className="p-1.5 hover:bg-slate-100 rounded-lg"><X size={16} className="text-slate-500" /></button>
              </div>
              <form onSubmit={handleCreateSession} className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Titre de la séance</label>
                  <input type="text" required placeholder="ex: Séance 3 — Réseaux" value={newTitle}
                    onChange={e => setNewTitle(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-primary outline-none" />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Cours rattaché</label>
                  <select value={newCourseId} onChange={e => setNewCourseId(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-primary outline-none">
                    <option value="">-- Aucun --</option>
                    {courses.map(c => <option key={c.id} value={c.id}>{c.title}</option>)}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1 flex items-center justify-between">
                    <span className="flex items-center gap-1.5">
                      <Video size={13} className="text-[#5B5FC7]" /> Lien Teams / Visioconférence
                    </span>
                    <span className="text-[10px] text-slate-400 font-normal">optionnel</span>
                  </label>
                  <input type="url" placeholder="https://teams.microsoft.com/l/meetup-join/..." value={newTeamsUrl}
                    onChange={e => setNewTeamsUrl(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-[#5B5FC7] outline-none" />
                </div>
                <div className="flex items-center justify-end gap-2 pt-2">
                  <button type="button" onClick={() => setShowCreateModal(false)} className="px-4 py-2 rounded-xl text-xs font-bold text-slate-500 hover:bg-slate-100">Annuler</button>
                  <button type="submit" className="px-4 py-2 rounded-xl text-xs font-bold bg-primary text-white hover:bg-primary/90">Créer</button>
                </div>
              </form>
            </div>
          </div>
        )}

        {showCompareModal && (
          <SessionCompareModal
            courses={courses}
            token={token}
            onClose={() => setShowCompareModal(false)}
          />
        )}

        {selectedStudent && (
          <StudentDetailModal student={selectedStudent} sessionId={activeSession?.id} token={token} onClose={() => setSelectedStudent(null)} />
        )}

      </div>
    </Layout>
  );
}
