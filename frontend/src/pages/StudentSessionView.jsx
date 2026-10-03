import EngagementWebcamTracker from "../components/EngagementWebcamTracker";
import { useEffect, useState, useCallback } from "react";
import { useParams, Link } from "react-router-dom";
import {
  Video, Lock, Download, ScanFace,
  FileText, HelpCircle, Activity, CheckCircle2, AlertCircle,
  Eye, Smile, ArrowLeft, Loader2, BookOpen, Clock,
  ChevronDown, ChevronUp, TrendingUp, RefreshCcw,
} from "lucide-react";
import {
  ResponsiveContainer, AreaChart, Area,
  XAxis, YAxis, CartesianGrid, Tooltip, ReferenceLine, ReferenceArea,
} from "recharts";
import Layout from "../components/Layout";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { api } from "../lib/api";

// ─── Utilitaires ──────────────────────────────────────────────────────────────
const scoreColor = (s) =>
  s >= 80 ? "#22c55e" : s >= 70 ? "#4ade80" : s >= 60 ? "#f59e0b" : s >= 40 ? "#f97316" : "#ef4444";
const scoreLabel = (s) =>
  s >= 80 ? "Excellent" : s >= 70 ? "Bon" : s >= 60 ? "Moyen" : s >= 40 ? "Faible" : "Critique";

// ─── Nettoyer les phrases LLM ─────────────────────────────────────────────────
function cleanLLMText(text) {
  if (!text) return text;
  const introPatterns = [
    /^(absolument\s*!?\s*voici\s+[^\n]+\n+)/i,
    /^(bien\s+s[uû]r\s*!?\s*voici\s+[^\n]+\n+)/i,
    /^(voici\s+un\s+r[ée]sum[ée]\s+[^\n]+\n+)/i,
    /^(ce\s+r[ée]sum[ée]\s+couvre\s+[^\n]+\n+)/i,
  ];
  const conclusionPatterns = [
    /(\n+ce\s+r[ée]sum[ée]\s+couvre[^\n]+)$/i,
    /(\n+j['']esp[eè]re\s+que[^\n]+)$/i,
  ];
  let cleaned = text.trim();
  for (const p of introPatterns) cleaned = cleaned.replace(p, "");
  for (const p of conclusionPatterns) cleaned = cleaned.replace(p, "");
  cleaned = cleaned.replace(/^\n+/, "");
  return cleaned.trim();
}

// ─── Résumé formaté (même design que TeacherDashboard) ───────────────────────
function FormattedContent({ text }) {
  if (!text) return null;
  const lines = text.split("\n");
  const elements = [];
  let key = 0;
  for (const raw of lines) {
    const line = raw.trim();
    if (!line) { elements.push(<div key={key++} className="h-2" />); continue; }
    const h2match = line.match(/^\*{1,2}(.+?)\*{1,2}:?\s*$/);
    const isBullet = line.startsWith("* ") || line.startsWith("- ");
    const isNumbered = /^\d+\./.test(line);
    if (h2match && !isBullet) {
      elements.push(
        <p key={key++} className="text-[13px] font-extrabold text-primary mt-4 mb-1 flex items-center gap-1.5">
          <span className="w-1 h-4 bg-primary/40 rounded-full inline-block" />
          {h2match[1]}
        </p>
      );
    } else if (isBullet) {
      const content = line.replace(/^\*\s+|\-\s+/, "");
      const parts = content.split(/\*\*(.+?)\*\*/g);
      elements.push(
        <div key={key++} className="flex items-start gap-2 text-[12px] text-slate-700 leading-relaxed">
          <span className="mt-1.5 w-1.5 h-1.5 rounded-full bg-primary/40 shrink-0" />
          <span>{parts.map((p, i) => i % 2 === 1 ? <strong key={i} className="text-slate-900 font-bold">{p}</strong> : p)}</span>
        </div>
      );
    } else if (isNumbered) {
      const num = line.match(/^(\d+)\./)?.[1];
      const content = line.replace(/^\d+\.\s*/, "");
      const parts = content.split(/\*\*(.+?)\*\*/g);
      elements.push(
        <div key={key++} className="flex items-start gap-2 text-[12px] text-slate-700 leading-relaxed mt-1">
          <span className="mt-0.5 w-5 h-5 rounded-full bg-indigo-100 text-indigo-700 text-[10px] font-extrabold flex items-center justify-center shrink-0">{num}</span>
          <span>{parts.map((p, i) => i % 2 === 1 ? <strong key={i} className="text-slate-900 font-bold">{p}</strong> : p)}</span>
        </div>
      );
    } else {
      const parts = line.split(/\*\*(.+?)\*\*/g);
      elements.push(
        <p key={key++} className="text-[12px] text-slate-700 leading-relaxed">
          {parts.map((p, i) => i % 2 === 1 ? <strong key={i} className="text-slate-900 font-bold">{p}</strong> : p)}
        </p>
      );
    }
  }
  return <div className="space-y-0.5">{elements}</div>;
}

// ─── Section collapsible — même design que TeacherDashboard ──────────────────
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

// ─── Composant principal ──────────────────────────────────────────────────────
export default function StudentSessionView() {
  const { sessionId } = useParams();
  const { token } = useAuth();
  const toast = useToast();

  const [sessionDetail, setSessionDetail] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showCourseViewer, setShowCourseViewer] = useState(false);

  // Quiz state
  const [quizQuestions, setQuizQuestions] = useState([]);
  const [selectedAnswers, setSelectedAnswers] = useState({});
  const [quizSubmitted, setQuizSubmitted] = useState(false);
  const [quizScore, setQuizScore] = useState(null);
  const [quizRank, setQuizRank] = useState(null);
  const [submittingQuiz, setSubmittingQuiz] = useState(false);

  const loadDetail = useCallback(async (isInitial = false) => {
    if (!sessionId) return;
    if (isInitial) setLoading(true);
    try {
      const data = await api.studentSessionDetail(sessionId, token);
      setSessionDetail(data);
      if (data?.quiz && data?.has_quiz) {
        try {
          const parsed = typeof data.quiz === "string" ? JSON.parse(data.quiz) : data.quiz;
          setQuizQuestions(Array.isArray(parsed) ? parsed : (parsed.questions || []));
        } catch { setQuizQuestions([]); }
      } else if (!data?.has_quiz) {
        setQuizQuestions([]);
      }
      // Vérifier si déjà soumis
      if (data?.has_quiz) {
        try {
          const prev = await api.getMyQuizSubmission(sessionId, token);
          if (prev?.submitted) {
            setQuizSubmitted(true);
            setQuizScore({ score: prev.score, total: prev.total, pct: prev.score_pct, submittedAt: prev.submitted_at });
            setQuizRank({ rank: prev.rank, total: prev.total_students });
          }
        } catch { /* silencieux */ }
      }
    } catch (err) {
      if (isInitial) toast.error(err.message || "Erreur de chargement.");
    } finally {
      if (isInitial) setLoading(false);
    }
  }, [sessionId, token]);

  useEffect(() => {
    loadDetail(true);
    const interval = setInterval(() => {
      loadDetail(false);
    }, 3000);
    return () => clearInterval(interval);
  }, [sessionId, token]);

  const handleSelectAnswer = (qIdx, oIdx) => {
    if (quizSubmitted) return;
    setSelectedAnswers(prev => ({ ...prev, [qIdx]: oIdx }));
  };

  const handleSubmitQuiz = async () => {
    if (!quizQuestions.length || submittingQuiz) return;
    setSubmittingQuiz(true);
    try {
      // Convertir les clés en string pour l'API
      const answersForApi = {};
      Object.entries(selectedAnswers).forEach(([k, v]) => { answersForApi[String(k)] = v; });
      const res = await api.submitQuiz(sessionId, answersForApi, token);
      setQuizScore({ score: res.score, total: res.total, pct: res.score_pct, submittedAt: res.submitted_at });
      setQuizRank({ rank: res.rank, total: null });
      setQuizSubmitted(true);
      toast.success(res.message || `Quiz soumis ! ${res.score}/${res.total}`);
    } catch (err) {
      toast.error(err.message || "Erreur lors de la soumission.");
    } finally {
      setSubmittingQuiz(false);
    }
  };

  if (loading) {
    return (
      <Layout title="Séance" breadcrumb="Espace étudiant">
        <div className="py-20 flex flex-col items-center gap-3">
          <Loader2 size={32} className="animate-spin text-primary" />
          <p className="text-xs text-slate-500">Chargement…</p>
        </div>
      </Layout>
    );
  }

  if (!sessionDetail) {
    return (
      <Layout title="Séance introuvable" breadcrumb="Espace étudiant">
        <div className="bg-white p-10 rounded-2xl border text-center space-y-4">
          <AlertCircle size={36} className="text-amber-500 mx-auto" />
          <p className="text-xs text-slate-600">Séance introuvable ou accès non autorisé.</p>
          <Link to="/espace-etudiant" className="inline-flex items-center gap-2 px-4 py-2 bg-primary text-white rounded-xl text-xs font-bold">
            <ArrowLeft size={14} /> Retour
          </Link>
        </div>
      </Layout>
    );
  }

  const { my_engagement, has_summary, has_quiz, pdf_filename } = sessionDetail;

  return (
    <Layout title={sessionDetail.title} breadcrumb={`Mes Cours > ${sessionDetail.course_title || "Séance"}`}>
      <div className="space-y-4 max-w-4xl">

        {/* Header */}
        <div className="relative overflow-hidden bg-gradient-to-r from-primary via-red-700 to-primary-dark text-white p-5 rounded-2xl shadow-md flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          {/* Motif décoratif ESPRIT */}
          <div className="pointer-events-none absolute -top-8 -right-8 w-40 h-40 rounded-full bg-white/10" />
          <div className="pointer-events-none absolute -bottom-10 -left-6 w-28 h-28 rounded-full bg-white/10" />
          <div className="pointer-events-none absolute top-2 right-28 w-16 h-16 rounded-full bg-white/[0.07]" />

          <div className="relative">
            <div className="flex items-center gap-2 mb-1 flex-wrap">
              <span className="text-[10px] font-extrabold uppercase tracking-widest text-white/80">
                {sessionDetail.course_title || "Cours"}
              </span>
              <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                sessionDetail.status === "active" ? "bg-emerald-500/30 text-white animate-pulse"
                : sessionDetail.status === "ended" ? "bg-white/20 text-white"
                : "bg-amber-500/20 text-amber-200"
              }`}>
                {sessionDetail.status === "active" ? "● En direct"
                 : sessionDetail.status === "ended" ? "✓ Terminée"
                 : "⏳ En attente"}
              </span>
            </div>
            <h2 className="text-base font-black">{sessionDetail.title}</h2>
            {sessionDetail.started_at && (
              <p className="text-xs text-white/80 mt-0.5 flex items-center gap-1.5">
                <Clock size={12} />
                {new Date(sessionDetail.started_at).toLocaleDateString("fr-FR")} à {new Date(sessionDetail.started_at).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })}
              </p>
            )}
          </div>
          <div className="flex items-center gap-2.5 flex-wrap self-start sm:self-center">
            {sessionDetail?.status === "active" && sessionDetail?.teams_url && (
              sessionDetail.is_presence_validated ? (
                <a href={sessionDetail.teams_url} target="_blank" rel="noopener noreferrer"
                  title="Rejoindre la réunion Microsoft Teams"
                  className="relative inline-flex items-center gap-2 bg-[#5B5FC7] hover:bg-[#4b4fae] text-white border border-white/20 px-4 py-2 rounded-xl text-xs font-extrabold transition-all shadow-md animate-pulse">
                  <Video size={14} /> Rejoindre la réunion Teams
                </a>
              ) : (
                <div title="Validez votre présence par scan facial pour déverrouiller le lien Teams"
                  className="relative inline-flex items-center gap-1.5 bg-white/10 text-white/60 border border-white/10 px-3.5 py-2 rounded-xl text-xs font-semibold cursor-not-allowed">
                  <Lock size={13} /> Teams verrouillé
                </div>
              )
            )}
            <Link to="/espace-etudiant"
              className="relative inline-flex items-center gap-2 bg-white/10 hover:bg-white/20 text-white px-3.5 py-2 rounded-xl text-xs font-bold transition-all">
              <ArrowLeft size={14} /> Mes cours
            </Link>
          </div>
          {/* Accent bar en bas */}
          <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-white/40 via-white/20 to-white/40 rounded-b-2xl" />
        </div>

        {/* ── CAS 1 : Pas d'empreinte faciale ou pas de consentement RGPD ── */}
        {sessionDetail.status === "active" && (!sessionDetail.has_face_registered || !sessionDetail.has_rgpd_consent) && (
          <div className="rounded-2xl border border-amber-200 bg-amber-50/70 p-6 shadow-sm flex flex-col items-center text-center gap-4">
            <div className="w-14 h-14 rounded-full bg-amber-100 flex items-center justify-center text-amber-600 shadow-inner">
              <ScanFace size={30} />
            </div>
            <div>
              <h3 className="text-base font-extrabold text-amber-950">Empreinte faciale & Consentement requis</h3>
              <p className="text-xs text-amber-800/80 mt-1.5 max-w-md">
                Pour pouvoir assister à cette séance en direct et valider votre présence, vous devez préalablement enregistrer votre visage et accepter les conditions RGPD.
              </p>
            </div>
            <Link
              to="/espace-etudiant"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-amber-600 hover:bg-amber-700 text-white text-xs font-bold transition-all shadow-sm"
            >
              <ScanFace size={15} /> Configurer mon empreinte biométrique
            </Link>
          </div>
        )}

        {/* ── CAS 2 : Empreinte OK mais présence NON encore validée pour cette séance ── */}
        {sessionDetail.status === "active" && sessionDetail.has_face_registered && sessionDetail.has_rgpd_consent && !sessionDetail.is_presence_validated && (
          <div className="rounded-2xl border border-blue-200 bg-blue-50/70 p-6 shadow-sm flex flex-col items-center text-center gap-4">
            <div className="w-14 h-14 rounded-full bg-blue-100 flex items-center justify-center text-blue-600 shadow-inner">
              <ScanFace size={30} />
            </div>
            <div>
              <h3 className="text-base font-extrabold text-blue-950">Validation de présence requise</h3>
              <p className="text-xs text-blue-800/80 mt-1.5 max-w-md">
                Cette séance est actuellement en direct. Vous devez valider votre identité par reconnaissance faciale avant d'activer le suivi en direct et d'accéder au cours.
              </p>
            </div>
            <Link
              to="/espace-etudiant"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-primary hover:bg-primary/90 text-white text-xs font-bold transition-all shadow-sm"
            >
              <ScanFace size={15} /> 📸 Valider ma présence par reconnaissance faciale
            </Link>
          </div>
        )}

        {/* ── CAS 3 : Présence validée avec succès → Webcam IA active ── */}
        {sessionDetail.status === "active" && sessionDetail.is_presence_validated && (
          <div className="rounded-2xl border border-emerald-200 bg-white p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2.5">
                <span className="relative flex h-3 w-3">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
                  <span className="relative inline-flex rounded-full h-3 w-3 bg-emerald-500" />
                </span>
                <div>
                  <h3 className="text-sm font-extrabold text-slate-900">
                    Suivi d'engagement en direct · Webcam IA active
                  </h3>
                  <p className="text-[11px] text-slate-500">
                    Votre attention et présence sont analysées en temps réel par l'IA pendant la séance.
                  </p>
                </div>
              </div>
              <span className="text-[10px] font-extrabold uppercase px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-800 animate-pulse">
                ● En direct
              </span>
            </div>

            <EngagementWebcamTracker
              key={sessionId}
              sessionId={sessionId}
              token={token}
              onHistoryChange={() => {}}
            />
          </div>
        )}

        {/* Support de cours publié — Téléchargement direct avec flèche */}
        {pdf_filename && (
          <div className="flex items-center justify-between gap-3 bg-indigo-50 border border-indigo-200 rounded-2xl px-5 py-3.5 shadow-sm">
            <div className="flex items-center gap-3 min-w-0">
              <div className="w-9 h-9 rounded-xl bg-indigo-600 text-white flex items-center justify-center shrink-0 shadow-sm">
                <FileText size={18} />
              </div>
              <div className="min-w-0">
                <p className="text-xs font-bold text-indigo-950">Support de cours</p>
                <p className="text-[11px] text-indigo-600 font-medium truncate">📎 {pdf_filename}</p>
              </div>
            </div>
            <button
              onClick={async () => {
                try {
                  const { objectUrl } = await api.downloadCourseBlob(sessionId, token);
                  const a = document.createElement("a");
                  a.href = objectUrl;
                  a.download = pdf_filename || "support_cours";
                  a.click();
                  setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
                } catch (err) {
                  toast.error(err.message || "Erreur lors du téléchargement.");
                }
              }}
              title="Télécharger le support de cours"
              className="inline-flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-bold transition-all shadow-sm shrink-0"
            >
              <Download size={15} />
              <span>Télécharger</span>
            </button>
          </div>
        )}

        {/* Résumé du cours — collapsible, affiché seulement si publié */}
        {has_summary && sessionDetail.summary ? (
          <CollapsibleSection title="Résumé du cours" icon={BookOpen}
            iconColor="text-indigo-600" defaultOpen={false}
            badge="Disponible" badgeColor="bg-indigo-100 text-indigo-700">
            <div className="pt-4 p-4 bg-slate-50 rounded-xl border border-slate-200">
              <FormattedContent text={cleanLLMText(sessionDetail.summary)} />
            </div>
          </CollapsibleSection>
        ) : (
          !has_summary && (
            <div className="flex items-center gap-3 bg-amber-50 border border-amber-200 rounded-2xl px-5 py-3.5">
              <BookOpen size={16} className="text-amber-500 shrink-0" />
              <p className="text-xs text-amber-700">Le résumé du cours n'a pas encore été publié par l'enseignant.</p>
            </div>
          )
        )}

        {/* Quiz — collapsible, affiché seulement si publié */}
        {has_quiz && quizQuestions.length > 0 ? (
          <CollapsibleSection title="Quiz" icon={HelpCircle}
            iconColor="text-purple-600" defaultOpen={false}
            badge={quizSubmitted ? `${quizScore?.score}/${quizScore?.total}` : `${quizQuestions.length} questions`}
            badgeColor={quizSubmitted ? "bg-emerald-100 text-emerald-700" : "bg-indigo-100 text-indigo-700"}>
            <div className="pt-4 space-y-4">
              {/* Score */}
              {quizSubmitted && quizScore && (
                <div className="p-4 rounded-xl bg-indigo-50 border border-indigo-200 flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <CheckCircle2 size={22} className="text-indigo-600 shrink-0" />
                    <div>
                      <p className="text-xs font-black text-indigo-900">
                        {quizScore.score} / {quizScore.total} ({quizScore.pct ?? Math.round((quizScore.score / quizScore.total) * 100)}%)
                      </p>
                      <p className="text-[11px] text-indigo-600 mt-0.5">
                        {quizScore.score === quizScore.total ? "🎉 Parfait !" : quizScore.score >= quizScore.total / 2 ? "👍 Bien joué !" : "💪 Encore un effort !"}
                        {quizRank?.rank && <span className="ml-2">· Rang #{quizRank.rank}</span>}
                      </p>
                      {quizScore.submittedAt && (
                        <p className="text-[10px] text-indigo-400 mt-0.5">
                          Déposé le {new Date(quizScore.submittedAt).toLocaleDateString("fr-FR")} à {new Date(quizScore.submittedAt).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })}
                        </p>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* Questions */}
              {quizQuestions.map((q, qIdx) => {
                const userAns = selectedAnswers[qIdx];
                const isCorrect = userAns === q.correct_index;
                return (
                  <div key={qIdx} className="p-4 bg-white rounded-xl border border-slate-200 space-y-2.5">
                    <p className="text-xs font-bold text-slate-900">{qIdx + 1}. {q.question}</p>
                    <div className="space-y-1.5">
                      {(q.options || []).map((opt, oIdx) => {
                        const isSelected = userAns === oIdx;
                        let cls = "bg-slate-50 border-slate-200 text-slate-700 hover:bg-slate-100";
                        if (quizSubmitted) {
                          if (oIdx === q.correct_index) cls = "bg-emerald-50 border-emerald-300 text-emerald-900 font-bold";
                          else if (isSelected && !isCorrect) cls = "bg-rose-50 border-rose-300 text-rose-800";
                        } else if (isSelected) cls = "bg-indigo-50 border-indigo-300 text-indigo-900 font-bold";
                        return (
                          <button key={oIdx} onClick={() => handleSelectAnswer(qIdx, oIdx)} disabled={quizSubmitted}
                            className={`w-full text-left p-2.5 rounded-lg border text-xs transition-all flex items-center justify-between ${cls}`}>
                            <span>{opt}</span>
                            {quizSubmitted && oIdx === q.correct_index && (
                              <span className="text-[10px] font-bold text-emerald-600 bg-emerald-100 px-2 py-0.5 rounded shrink-0">✓ Correcte</span>
                            )}
                          </button>
                        );
                      })}
                    </div>
                    {quizSubmitted && q.explanation && (
                      <p className="text-[11px] text-slate-500 bg-slate-50 p-2.5 rounded-lg border border-slate-100 italic">
                        💡 {q.explanation}
                      </p>
                    )}
                  </div>
                );
              })}

              {!quizSubmitted && (
                <div className="flex justify-end">
                  <button onClick={handleSubmitQuiz}
                    disabled={Object.keys(selectedAnswers).length < quizQuestions.length || submittingQuiz}
                    className="px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-bold transition-all disabled:opacity-50 flex items-center gap-2">
                    {submittingQuiz && <Loader2 size={13} className="animate-spin" />}
                    Valider mes réponses ({Object.keys(selectedAnswers).length}/{quizQuestions.length})
                  </button>
                </div>
              )}
            </div>
          </CollapsibleSection>
        ) : (
          !has_quiz && (
            <div className="flex items-center gap-3 bg-slate-50 border border-slate-200 rounded-2xl px-5 py-3.5">
              <HelpCircle size={16} className="text-slate-400 shrink-0" />
              <p className="text-xs text-slate-500">Le quiz n'a pas encore été publié par l'enseignant.</p>
            </div>
          )
        )}

        {/* Mon engagement — affiché UNIQUEMENT lorsque la séance est terminée (bilan global) */}
        {sessionDetail.status !== "active" && (
          <CollapsibleSection title="Bilan d'engagement de la séance" icon={Activity}
            iconColor="text-emerald-600" defaultOpen={true}>
          <div className="pt-4">
            {!my_engagement ? (
              <p className="text-xs text-slate-400 py-4 text-center">
                Aucune donnée d'engagement enregistrée pour vous durant cette séance.
              </p>
            ) : (
              <div className="space-y-5">
                {/* KPIs personnels harmonisés avec progression et seuils CDC */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5 sm:gap-3">
                  {/* Carte 1 : Score Global */}
                  <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs hover:shadow-md transition-all p-3.5 sm:p-4 flex flex-col justify-between">
                    <div>
                      {/* Ligne 1 : Icône + Titre complet */}
                      <div className="flex items-center gap-2 mb-1.5">
                        <div className="w-7 h-7 rounded-xl bg-amber-50 text-amber-500 flex items-center justify-center shrink-0">
                          <Activity size={15} />
                        </div>
                        <span className="text-xs uppercase font-extrabold tracking-wide text-slate-700">
                          Score Global
                        </span>
                      </div>

                      {/* Ligne 2 : Poids séparé */}
                      <div className="mb-2">
                        <span className="inline-block text-[10px] font-bold px-2 py-0.5 rounded-full border bg-amber-50 text-amber-700 border-amber-200/80">
                          Poids : 100%
                        </span>
                      </div>

                      {/* Valeur & sous-titre */}
                      <div className="my-1.5">
                        <div className="flex items-baseline gap-1">
                          <span className="text-2xl sm:text-3xl font-black text-amber-500 tracking-tight">
                            {my_engagement.avg_score}
                          </span>
                          <span className="text-xs font-bold text-slate-400">/ 100</span>
                        </div>
                        <p className="text-[11px] text-slate-400 font-medium mt-0.5 truncate">
                          Moyenne globale de séance
                        </p>
                      </div>
                    </div>

                    {/* Footer : Jauge + Seuil & Badge */}
                    <div className="mt-3 pt-2.5 border-t border-slate-100">
                      <div className="h-1.5 w-full bg-slate-100 rounded-full overflow-hidden mb-2">
                        <div
                          className={`h-full rounded-full transition-all duration-500 ${
                            my_engagement.avg_score >= 70
                              ? "bg-emerald-500"
                              : my_engagement.avg_score >= 50
                              ? "bg-amber-500"
                              : "bg-rose-500"
                          }`}
                          style={{ width: `${Math.min(100, Math.max(0, my_engagement.avg_score))}%` }}
                        />
                      </div>
                      <div className="flex justify-between items-center gap-1.5">
                        <span className="text-[10px] text-slate-400 font-medium shrink-0">
                          Seuil : &gt; 70
                        </span>
                        <span className={`inline-flex items-center gap-1 text-[10px] font-bold px-2 py-0.5 rounded-full border shrink-0 ${
                          my_engagement.avg_score >= 70
                            ? "bg-emerald-50 text-emerald-700 border-emerald-200/80"
                            : my_engagement.avg_score >= 50
                            ? "bg-amber-50 text-amber-700 border-amber-200/80"
                            : "bg-rose-50 text-rose-700 border-rose-200/80"
                        }`}>
                          {my_engagement.avg_score >= 70 ? (
                            <><CheckCircle2 size={10} /> Bon</>
                          ) : my_engagement.avg_score >= 50 ? (
                            "Moyen"
                          ) : (
                            <><AlertCircle size={10} /> Critique</>
                          )}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Carte 2 : Présence Visage */}
                  <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs hover:shadow-md transition-all p-3.5 sm:p-4 flex flex-col justify-between">
                    <div>
                      {/* Ligne 1 : Icône + Titre complet */}
                      <div className="flex items-center gap-2 mb-1.5">
                        <div className="w-7 h-7 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center shrink-0">
                          <ScanFace size={15} />
                        </div>
                        <span className="text-xs uppercase font-extrabold tracking-wide text-slate-700">
                          Présence Visage
                        </span>
                      </div>

                      {/* Ligne 2 : Poids séparé */}
                      <div className="mb-2">
                        <span className="inline-block text-[10px] font-bold px-2 py-0.5 rounded-full border bg-blue-50 text-blue-700 border-blue-200/80">
                          Poids : 40%
                        </span>
                      </div>

                      {/* Valeur & sous-titre */}
                      <div className="my-1.5">
                        <div className="flex items-baseline gap-0.5">
                          <span className="text-2xl sm:text-3xl font-black text-blue-600 tracking-tight">
                            {my_engagement.presence_rate}
                          </span>
                          <span className="text-xs font-bold text-slate-400">%</span>
                        </div>
                        <p className="text-[11px] text-slate-400 font-medium mt-0.5 truncate">
                          {my_engagement.present_minutes && my_engagement.total_minutes
                            ? `${my_engagement.present_minutes} min / ${my_engagement.total_minutes} min`
                            : "Temps visage détecté"}
                        </p>
                      </div>
                    </div>

                    {/* Footer : Jauge + Seuil & Badge */}
                    <div className="mt-3 pt-2.5 border-t border-slate-100">
                      <div className="h-1.5 w-full bg-slate-100 rounded-full overflow-hidden mb-2">
                        <div
                          className={`h-full rounded-full transition-all duration-500 ${
                            my_engagement.presence_rate >= 80 ? "bg-emerald-500" : "bg-blue-500"
                          }`}
                          style={{ width: `${Math.min(100, Math.max(0, my_engagement.presence_rate))}%` }}
                        />
                      </div>
                      <div className="flex justify-between items-center gap-1.5">
                        <span className="text-[10px] text-slate-400 font-medium shrink-0">
                          Seuil : &gt; 80%
                        </span>
                        <span className={`inline-flex items-center gap-1 text-[10px] font-bold px-2 py-0.5 rounded-full border shrink-0 ${
                          my_engagement.presence_rate >= 80
                            ? "bg-emerald-50 text-emerald-700 border-emerald-200/80"
                            : "bg-amber-50 text-amber-700 border-amber-200/80"
                        }`}>
                          {my_engagement.presence_rate >= 80 ? (
                            <><CheckCircle2 size={10} /> Conforme</>
                          ) : (
                            <><AlertCircle size={10} /> À améliorer</>
                          )}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Carte 3 : Direction Regard */}
                  <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs hover:shadow-md transition-all p-3.5 sm:p-4 flex flex-col justify-between">
                    <div>
                      {/* Ligne 1 : Icône + Titre complet */}
                      <div className="flex items-center gap-2 mb-1.5">
                        <div className="w-7 h-7 rounded-xl bg-sky-50 text-sky-600 flex items-center justify-center shrink-0">
                          <Eye size={15} />
                        </div>
                        <span className="text-xs uppercase font-extrabold tracking-wide text-slate-700">
                          Direction Regard
                        </span>
                      </div>

                      {/* Ligne 2 : Poids séparé */}
                      <div className="mb-2">
                        <span className="inline-block text-[10px] font-bold px-2 py-0.5 rounded-full border bg-sky-50 text-sky-700 border-sky-200/80">
                          Poids : 30%
                        </span>
                      </div>

                      {/* Valeur & sous-titre */}
                      <div className="my-1.5">
                        <div className="flex items-baseline gap-0.5">
                          <span className="text-2xl sm:text-3xl font-black text-sky-600 tracking-tight">
                            {my_engagement.avg_gaze}
                          </span>
                          <span className="text-xs font-bold text-slate-400">%</span>
                        </div>
                        <p className="text-[11px] text-slate-400 font-medium mt-0.5 truncate">
                          Orientation vers l'écran
                        </p>
                      </div>
                    </div>

                    {/* Footer : Jauge + Seuil & Badge */}
                    <div className="mt-3 pt-2.5 border-t border-slate-100">
                      <div className="h-1.5 w-full bg-slate-100 rounded-full overflow-hidden mb-2">
                        <div
                          className={`h-full rounded-full transition-all duration-500 ${
                            my_engagement.avg_gaze >= 70 ? "bg-emerald-500" : "bg-sky-500"
                          }`}
                          style={{ width: `${Math.min(100, Math.max(0, my_engagement.avg_gaze))}%` }}
                        />
                      </div>
                      <div className="flex justify-between items-center gap-1.5">
                        <span className="text-[10px] text-slate-400 font-medium shrink-0">
                          Seuil : &gt; 70%
                        </span>
                        <span className={`inline-flex items-center gap-1 text-[10px] font-bold px-2 py-0.5 rounded-full border shrink-0 ${
                          my_engagement.avg_gaze >= 70
                            ? "bg-emerald-50 text-emerald-700 border-emerald-200/80"
                            : "bg-amber-50 text-amber-700 border-amber-200/80"
                        }`}>
                          {my_engagement.avg_gaze >= 70 ? (
                            <><CheckCircle2 size={10} /> Conforme</>
                          ) : (
                            <><AlertCircle size={10} /> À améliorer</>
                          )}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Carte 4 : Expression Faciale */}
                  <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs hover:shadow-md transition-all p-3.5 sm:p-4 flex flex-col justify-between">
                    <div>
                      {/* Ligne 1 : Icône + Titre complet */}
                      <div className="flex items-center gap-2 mb-1.5">
                        <div className="w-7 h-7 rounded-xl bg-purple-50 text-purple-600 flex items-center justify-center shrink-0">
                          <Smile size={15} />
                        </div>
                        <span className="text-xs uppercase font-extrabold tracking-wide text-slate-700">
                          Expression Faciale
                        </span>
                      </div>

                      {/* Ligne 2 : Poids séparé */}
                      <div className="mb-2">
                        <span className="inline-block text-[10px] font-bold px-2 py-0.5 rounded-full border bg-purple-50 text-purple-700 border-purple-200/80">
                          Poids : 30%
                        </span>
                      </div>

                      {/* Valeur & sous-titre */}
                      <div className="my-1.5">
                        <div className="flex items-baseline gap-0.5">
                          <span className="text-2xl sm:text-3xl font-black text-purple-600 tracking-tight">
                            {my_engagement.avg_expression}
                          </span>
                          <span className="text-xs font-bold text-slate-400">%</span>
                        </div>
                        <p className="text-[11px] text-slate-400 font-medium mt-0.5 truncate">
                          Émotions positives
                        </p>
                      </div>
                    </div>

                    {/* Footer : Jauge + Seuil & Badge */}
                    <div className="mt-3 pt-2.5 border-t border-slate-100">
                      <div className="h-1.5 w-full bg-slate-100 rounded-full overflow-hidden mb-2">
                        <div
                          className={`h-full rounded-full transition-all duration-500 ${
                            my_engagement.avg_expression >= 60 ? "bg-emerald-500" : "bg-purple-500"
                          }`}
                          style={{ width: `${Math.min(100, Math.max(0, my_engagement.avg_expression))}%` }}
                        />
                      </div>
                      <div className="flex justify-between items-center gap-1.5">
                        <span className="text-[10px] text-slate-400 font-medium shrink-0">
                          Seuil : &gt; 60%
                        </span>
                        <span className={`inline-flex items-center gap-1 text-[10px] font-bold px-2 py-0.5 rounded-full border shrink-0 ${
                          my_engagement.avg_expression >= 60
                            ? "bg-emerald-50 text-emerald-700 border-emerald-200/80"
                            : "bg-amber-50 text-amber-700 border-amber-200/80"
                        }`}>
                          {my_engagement.avg_expression >= 60 ? (
                            <><CheckCircle2 size={10} /> Conforme</>
                          ) : (
                            <><AlertCircle size={10} /> À améliorer</>
                          )}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Graphe personnel — données individuelles depuis BDD uniquement */}
                {my_engagement.timeline && my_engagement.timeline.length > 0 && (() => {
                  const tl = my_engagement.timeline;
                  // Identification des zones de décrochage (sous le seuil 50%)
                  const dropoffZones = [];
                  let dStart = null;
                  tl.forEach((d, idx) => {
                    const sc = d.score ?? 0;
                    if (sc < 50) {
                      if (dStart === null) dStart = d.label;
                    } else {
                      if (dStart !== null) {
                        dropoffZones.push({ x1: dStart, x2: tl[Math.max(0, idx - 1)]?.label });
                        dStart = null;
                      }
                    }
                  });
                  if (dStart !== null) {
                    dropoffZones.push({ x1: dStart, x2: tl[tl.length - 1]?.label });
                  }

                  // Rendu personnalisé des points d'alerte / décrochage (triangles jaunes)
                  const renderAlertDot = (props) => {
                    const { cx, cy, payload, index } = props;
                    if (!payload || cx == null || cy == null) return null;
                    const prev = tl[index - 1];
                    const next = tl[index + 1];
                    const isEntry = payload.score < 50 && (!prev || (prev.score ?? 0) >= 50);
                    const isExit = payload.score < 50 && (!next || (next.score ?? 0) >= 50);

                    if (isEntry || isExit) {
                      return (
                        <g key={`alert-dot-${index}`} transform={`translate(${cx - 7}, ${cy - 14})`}>
                          <polygon points="7,1 13,13 1,13" fill="#eab308" stroke="#a16207" strokeWidth="1" />
                          <text x="7" y="11" fill="#000" fontSize="8" fontWeight="bold" textAnchor="middle">!</text>
                        </g>
                      );
                    }
                    return null;
                  };

                  return (
                    <div>
                      <p className="text-xs font-bold text-slate-600 mb-2 flex items-center gap-1.5">
                        <TrendingUp size={13} className="text-indigo-500" /> Évolution de votre engagement durant la séance
                      </p>
                      <div className="bg-white rounded-xl border border-slate-200 p-3">
                        <ResponsiveContainer width="100%" height={220}>
                          <AreaChart data={tl} margin={{ top: 10, right: 15, left: -15, bottom: 0 }}>
                            <defs>
                              <linearGradient id="personalGrad" x1="0" y1="0" x2="0" y2="1">
                                <stop offset="5%" stopColor="#6366f1" stopOpacity={0.25} />
                                <stop offset="95%" stopColor="#6366f1" stopOpacity={0.02} />
                              </linearGradient>
                            </defs>
                            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" vertical={false} />
                            <XAxis
                              dataKey="label"
                              tick={{ fontSize: 10, fill: "#94a3b8" }}
                              axisLine={false}
                              tickLine={false}
                              interval={Math.max(0, Math.floor(tl.length / 6) - 1)}
                            />
                            <YAxis
                              domain={[0, 100]}
                              ticks={[0, 25, 50, 75, 100]}
                              tick={{ fontSize: 10, fill: "#94a3b8" }}
                              axisLine={false}
                              tickLine={false}
                            />
                            <Tooltip
                              content={({ active, payload }) => {
                                if (!active || !payload?.length) return null;
                                const v = payload[0].value;
                                const color = v >= 80 ? "#22c55e" : v >= 70 ? "#4ade80" : v >= 60 ? "#f59e0b" : v >= 40 ? "#f97316" : "#ef4444";
                                return (
                                  <div className="bg-slate-900/90 text-white rounded-xl px-3 py-2 text-xs shadow-xl">
                                    <p className="font-bold" style={{ color }}>{v?.toFixed(1)} / 100</p>
                                    <p className="text-slate-400 text-[10px]">{payload[0].payload.label}</p>
                                  </div>
                                );
                              }}
                            />
                            {/* Zones grisées sous le seuil 50% */}
                            {dropoffZones.map((z, i) => (
                              <ReferenceArea
                                key={`zone-${i}`}
                                x1={z.x1}
                                x2={z.x2}
                                y1={0}
                                y2={50}
                                fill="#cbd5e1"
                                fillOpacity={0.45}
                              />
                            ))}
                            {/* Ligne rouge du Seuil 50% */}
                            <ReferenceLine
                              y={50}
                              stroke="#f87171"
                              strokeDasharray="4 4"
                              strokeWidth={1.5}
                              label={{ value: "Seuil 50%", fill: "#ef4444", fontSize: 9, position: "insideBottomRight", dy: 12 }}
                            />
                            <Area
                              type="monotone"
                              dataKey="score"
                              stroke="#4f46e5"
                              strokeWidth={2}
                              fill="url(#personalGrad)"
                              dot={renderAlertDot}
                              activeDot={{ r: 4, fill: "#4f46e5", stroke: "#fff", strokeWidth: 2 }}
                            />
                          </AreaChart>
                        </ResponsiveContainer>
                      </div>
                      <p className="text-[10px] text-slate-400 mt-2 text-center">
                        {my_engagement.total_records} mesures enregistrées depuis la BDD
                      </p>
                    </div>
                  );
                })()}
              </div>
            )}
          </div>
        </CollapsibleSection>
        )}

      </div>
    </Layout>
  );
}
