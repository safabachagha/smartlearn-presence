import { useCallback, useEffect, useRef, useState } from "react";
import {
  PlusCircle, Play, Square, Users, Clock, History, UploadCloud,
  RefreshCcw, X, CheckCircle2, Calendar, FileText, HelpCircle,
  BookOpen, Sparkles, Loader2, ChevronDown, ChevronUp, Trash2
} from "lucide-react";
import Layout from "../components/Layout";
import Card from "../components/Card";
import Badge from "../components/Badge";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { api, getBackendHost } from "../lib/api";

// ── Couleur dynamique selon score ─────────────────────────────────────────────
const scoreColor = (s) =>
  s >= 80 ? "#22c55e" : s >= 70 ? "#84cc16" : s >= 60 ? "#f59e0b" : "#ef4444";

export default function SessionsPage() {
  const { token } = useAuth();
  const toast = useToast();

  const [sessions, setSessions] = useState(null);
  const [creating, setCreating] = useState(false);
  const [title, setTitle] = useState("");
  const [selectedSessionId, setSelectedSessionId] = useState(null);
  const [sessionDetail, setSessionDetail] = useState(null);
  const [selectedPhoto, setSelectedPhoto] = useState(null);
  const [manualEmail, setManualEmail] = useState("");
  const [manualLoading, setManualLoading] = useState(false);
  const [manualSuccess, setManualSuccess] = useState("");

  // ── RAG states ────────────────────────────────────────────────────────────
  const [uploadFile, setUploadFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadedSessions, setUploadedSessions] = useState({}); // session_id → chunks_count
  const [ragLoading, setRagLoading] = useState(false);
  const [ragSummary, setRagSummary] = useState(null);            // texte résumé
  const [ragQuiz, setRagQuiz] = useState(null);                  // liste questions
  const [ragRecommendations, setRagRecommendations] = useState(null); // recommendations finales
  const [showQuiz, setShowQuiz] = useState(false);
  const [quizAnswers, setQuizAnswers] = useState({});            // {i: selectedIndex}
  const [quizChecked, setQuizChecked] = useState(false);
  const [ragPanel, setRagPanel] = useState(false);               // panneau RAG ouvert/fermé
  const fileInputRef = useRef(null);

  const load = useCallback(async () => {
    try {
      // sessionHistory retourne { items, total, page, limit, pages }
      const result = await api.sessionHistory(token, 1, 100);
      const data = result?.items || result || [];
      setSessions(data);
      if (data && data.length > 0 && !selectedSessionId) {
        const active = data.find((s) => s.status === "active");
        setSelectedSessionId(active ? active.id : data[0].id);
      }
    } catch {
      toast.error("Impossible de récupérer l'historique des séances.");
      setSessions([]);
    }
  }, [token, toast, selectedSessionId]);

  useEffect(() => { load(); }, [load]);

  const loadDetail = useCallback(async () => {
    if (!selectedSessionId) { setSessionDetail(null); return; }
    try {
      const detail = await api.sessionDetail(selectedSessionId, token);
      setSessionDetail(detail);
    } catch { setSessionDetail(null); }
  }, [selectedSessionId, token]);

  useEffect(() => {
    loadDetail();
    const interval = setInterval(loadDetail, 5000);
    return () => clearInterval(interval);
  }, [loadDetail]);

  // ── Chargement automatique des artéfacts RAG sauvegardés ───────────────
  const loadSavedRagArtifacts = useCallback(async () => {
    if (!selectedSessionId) {
      setRagSummary(null); setRagQuiz(null); setRagRecommendations(null); return;
    }
    try {
      const saved = await api.ragSavedArtifacts(selectedSessionId, token);
      if (saved?.has_data) {
        if (saved.summary) setRagSummary(saved.summary);
        if (saved.quiz) {
          setRagQuiz(saved.quiz);
          setShowQuiz(true);
        }
        if (saved.recommendations) setRagRecommendations(saved.recommendations);
        setRagPanel(true);
      } else {
        setRagSummary(null); setRagQuiz(null); setRagRecommendations(null);
      }
    } catch {
      /* silencieux */
    }
  }, [selectedSessionId, token]);

  useEffect(() => {
    loadSavedRagArtifacts();
  }, [loadSavedRagArtifacts]);

  // ── Création séance ───────────────────────────────────────────────────────
  const createSession = async (e) => {
    e.preventDefault();
    if (!title.trim()) { toast.error("Veuillez saisir un titre de cours."); return; }
    setCreating(true);
    try {
      const res = await api.createSession(title.trim(), token);
      toast.success(`Séance « ${title.trim()} » créée avec succès.`);
      setTitle("");
      load();
      if (res?.id) setSelectedSessionId(res.id);
    } catch { toast.error("Erreur lors de la création de la séance."); }
    finally { setCreating(false); }
  };

  const startSession = async (id) => {
    try { await api.startSession(id, token); toast.success("Cours lancé !"); load(); }
    catch { toast.error("Erreur lors du lancement."); }
  };

  const endSession = async (id) => {
    try {
      setRagLoading(true);
      await api.endSession(id, token);
      toast.success("Cours terminé — Dual RAG (résumé, quiz, recommandations) déclenché !");
      await load();
      await loadSavedRagArtifacts();
    } catch {
      toast.error("Erreur lors de la fermeture de la séance.");
    } finally {
      setRagLoading(false);
    }
  };

  const validateManually = async () => {
    if (!manualEmail.trim() || !selectedSessionId) return;
    setManualLoading(true); setManualSuccess("");
    try {
      await api.manualAttend(selectedSessionId, manualEmail.trim(), token);
      setManualSuccess(`Présence de ${manualEmail.trim()} validée.`);
      setManualEmail(""); loadDetail();
    } catch (err) { toast.error(err.message || "Erreur lors du pointage manuel."); }
    finally { setManualLoading(false); }
  };

  // ── RAG : Upload du support de cours ─────────────────────────────────────
  const handleUpload = async () => {
    if (!uploadFile || !selectedSessionId) return;
    setUploading(true);
    try {
      const result = await api.ragIngest(selectedSessionId, uploadFile, token);
      setUploadedSessions((prev) => ({ ...prev, [selectedSessionId]: result.chunks_count }));
      toast.success(`Support de cours ingéré — ${result.chunks_count} blocs analysés.`);
      setUploadFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
    } catch (err) {
      toast.error(err.message || "Erreur lors de l'ingestion du fichier.");
    } finally { setUploading(false); }
  };

  // ── RAG : Générer résumé + quiz + recommandations ──────────────────────────
  const generateRagContent = async () => {
    if (!selectedSessionId) return;
    setRagLoading(true); setRagSummary(null); setRagQuiz(null); setRagRecommendations(null);
    setQuizAnswers({}); setQuizChecked(false); setShowQuiz(false);
    try {
      const [summaryRes, quizRes, recoRes] = await Promise.all([
        api.ragSummary(selectedSessionId, token).catch(() => null),
        api.ragQuiz(selectedSessionId, 5, token).catch(() => null),
        api.ragRecommendations(selectedSessionId, { presence: 90, score: 75, drop_periods: [] }, token).catch(() => null),
      ]);
      if (summaryRes?.summary) setRagSummary(summaryRes.summary);
      if (quizRes?.questions?.length > 0) setRagQuiz(quizRes.questions);
      else if (quizRes?.raw_response) setRagQuiz([{ raw: quizRes.raw_response }]);
      if (recoRes?.recommendations) setRagRecommendations(recoRes.recommendations);
      setRagPanel(true);
    } catch (err) {
      toast.error("Erreur lors de la génération RAG : " + (err.message || ""));
    } finally { setRagLoading(false); }
  };

  // ── RAG : Supprimer les données de la session (RGPD) ─────────────────────
  const deleteRagSession = async (sessionId) => {
    try {
      await api.ragDeleteSession(sessionId, token);
      setUploadedSessions((prev) => { const n = { ...prev }; delete n[sessionId]; return n; });
      if (selectedSessionId === sessionId) { setRagSummary(null); setRagQuiz(null); setRagPanel(false); }
      toast.success("Données du cours supprimées (conformité RGPD).");
    } catch { toast.error("Erreur lors de la suppression des données."); }
  };

  const activeSessions  = sessions?.filter((s) => s.status === "active")  || [];
  const pendingSessions = sessions?.filter((s) => s.status === "pending") || [];
  const endedSessions   = sessions?.filter((s) => s.status === "ended")   || [];
  const currentSession  = sessions?.find((s) => s.id === selectedSessionId);
  const attendees       = sessionDetail?.attendances || [];
  const allStudents     = sessionDetail?.students    || [];
  const hasUpload       = !!uploadedSessions[selectedSessionId];

  return (
    <Layout title="Espace enseignant" breadcrumb="Gestion des séances">
      <div className="space-y-6">

        {/* ── 1. CRÉATION DE SÉANCE ──────────────────────────────────────── */}
        <Card title="Créer une nouvelle séance de cours" icon={PlusCircle}>
          <form onSubmit={createSession} className="flex flex-col sm:flex-row gap-3">
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Ex : Cours de Machine Learning — Semaine 4"
              className="flex-1 rounded-xl border border-slate-200 px-4 py-2.5 text-xs focus:border-indigo-500 outline-none"
            />
            <button
              disabled={creating}
              className="rounded-xl bg-indigo-600 hover:bg-indigo-700 px-5 py-2.5 text-xs font-bold text-white transition-all disabled:opacity-60 shrink-0"
            >
              {creating ? "Création…" : "+ Créer la séance"}
            </button>
          </form>
        </Card>

        {/* ── 2. SÉANCES ACTIVES ET EN ATTENTE ──────────────────────────── */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

          {/* Séances actives */}
          <Card title={`Séances en cours (${activeSessions.length})`} icon={Clock}>
            {activeSessions.length === 0 ? (
              <p className="text-xs text-slate-400 font-medium py-4 text-center">Aucun cours en direct.</p>
            ) : (
              <div className="space-y-3">
                {activeSessions.map((s) => (
                  <div
                    key={s.id}
                    onClick={() => setSelectedSessionId(s.id)}
                    className={`p-4 rounded-xl border transition-all cursor-pointer ${
                      selectedSessionId === s.id
                        ? "border-emerald-500 bg-emerald-50/40 shadow-sm"
                        : "border-slate-200 bg-white hover:border-slate-300"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <div className="flex items-center gap-2">
                          <h4 className="text-xs font-bold text-slate-900">{s.title}</h4>
                          <span className="text-[10px] font-bold text-emerald-700 bg-emerald-100 px-2 py-0.5 rounded-full">● En direct</span>
                        </div>
                        <p className="text-[11px] text-slate-400 mt-1">ID : <code className="bg-slate-100 px-1 rounded">{s.id.slice(0, 8)}</code></p>
                      </div>
                      <button
                        onClick={(e) => { e.stopPropagation(); endSession(s.id); }}
                        className="flex items-center gap-1 rounded-lg bg-rose-600 hover:bg-rose-700 px-3 py-1.5 text-xs font-bold text-white transition-all shadow-sm"
                      >
                        <Square size={13} /> Terminer
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>

          {/* Séances en attente */}
          <Card title={`En attente (${pendingSessions.length})`} icon={Calendar}>
            {pendingSessions.length === 0 ? (
              <p className="text-xs text-slate-400 font-medium py-4 text-center">Aucune séance planifiée.</p>
            ) : (
              <div className="space-y-3">
                {pendingSessions.map((s) => (
                  <div
                    key={s.id}
                    onClick={() => setSelectedSessionId(s.id)}
                    className={`p-4 rounded-xl border transition-all cursor-pointer ${
                      selectedSessionId === s.id
                        ? "border-indigo-500 bg-indigo-50/40 shadow-sm"
                        : "border-slate-200 bg-white hover:border-slate-300"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <h4 className="text-xs font-bold text-slate-900">{s.title}</h4>
                        <p className="text-[11px] text-slate-400 mt-1">Créée le {new Date(s.created_at || Date.now()).toLocaleDateString("fr-FR")}</p>
                      </div>
                      <button
                        onClick={(e) => { e.stopPropagation(); startSession(s.id); }}
                        className="flex items-center gap-1 rounded-lg bg-emerald-600 hover:bg-emerald-700 px-3 py-1.5 text-xs font-bold text-white transition-all shadow-sm"
                      >
                        <Play size={13} /> Lancer
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>

        {/* ── 3. SUPPORT DE COURS + MODULE RAG ──────────────────────────── */}
        {currentSession && (
          <Card title={`Support de cours — ${currentSession.title}`} icon={UploadCloud}>

            {/* Upload */}
            <div className="flex flex-col sm:flex-row gap-3 items-start sm:items-end">
              <div className="flex-1">
                <label className="block text-[11px] font-bold text-slate-500 uppercase tracking-wider mb-1.5">
                  Joindre un support de cours (PDF, PPTX, DOCX, TXT)
                </label>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf,.pptx,.docx,.txt"
                  onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
                  className="block w-full text-xs text-slate-600 file:mr-3 file:py-2 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-bold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100 cursor-pointer"
                />
                {uploadFile && (
                  <p className="text-[11px] text-indigo-600 font-semibold mt-1">📄 {uploadFile.name}</p>
                )}
              </div>
              <button
                onClick={handleUpload}
                disabled={!uploadFile || uploading}
                className="rounded-xl bg-indigo-600 hover:bg-indigo-700 px-4 py-2.5 text-xs font-bold text-white transition-all disabled:opacity-50 flex items-center gap-2 shrink-0"
              >
                {uploading ? <Loader2 size={14} className="animate-spin" /> : <UploadCloud size={14} />}
                {uploading ? "Ingestion…" : "Ingérer le cours"}
              </button>
            </div>

            {/* Statut d'ingestion */}
            {hasUpload && (
              <div className="mt-4 flex flex-col sm:flex-row items-start sm:items-center gap-3 p-3 bg-emerald-50 border border-emerald-200 rounded-xl">
                <div className="flex items-center gap-2 flex-1">
                  <CheckCircle2 size={16} className="text-emerald-600 shrink-0" />
                  <div>
                    <p className="text-xs font-bold text-emerald-800">
                      Support de cours ingéré — {uploadedSessions[selectedSessionId]} blocs analysés
                    </p>
                    <p className="text-[11px] text-emerald-600">Le contenu est prêt pour la génération du résumé et du quiz.</p>
                  </div>
                </div>
                <div className="flex gap-2 shrink-0">
                  <button
                    onClick={generateRagContent}
                    disabled={ragLoading}
                    className="flex items-center gap-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 px-3 py-2 text-xs font-bold text-white transition-all disabled:opacity-60"
                  >
                    {ragLoading ? <Loader2 size={13} className="animate-spin" /> : <Sparkles size={13} />}
                    {ragLoading ? "Génération…" : "Générer résumé & Quiz"}
                  </button>
                  <button
                    onClick={() => deleteRagSession(selectedSessionId)}
                    className="p-2 rounded-xl border border-rose-200 text-rose-500 hover:bg-rose-50 transition-colors"
                    title="Supprimer les données du cours (RGPD)"
                  >
                    <Trash2 size={13} />
                  </button>
                </div>
              </div>
            )}

            {/* Bouton si pas encore ingéré mais séance terminée */}
            {!hasUpload && currentSession.status === "ended" && (
              <p className="mt-3 text-xs text-slate-400 text-center py-2">
                Importez le support de cours pour générer le résumé et le quiz de cette séance.
              </p>
            )}
          </Card>
        )}

        {/* ── 4. PANNEAU RÉSULTAT RAG : RÉSUMÉ + QUIZ + RECOMMANDATIONS ────── */}
        {(ragSummary || ragQuiz || ragRecommendations) && (
          <div className="space-y-5">

            {/* Résumé du cours */}
            {ragSummary && (
              <Card title="Résumé complet du cours" icon={FileText}>
                <div className="prose prose-sm max-w-none text-slate-700 text-xs leading-relaxed whitespace-pre-wrap">
                  {ragSummary}
                </div>
              </Card>
            )}

            {/* Quiz */}
            {ragQuiz && ragQuiz.length > 0 && !ragQuiz[0]?.raw && (
              <Card title={`Quiz — ${ragQuiz.length} question(s)`} icon={HelpCircle}>

                <div className="flex items-center justify-between mb-4">
                  <p className="text-xs text-slate-500">Questions générées à partir du contenu de ce cours.</p>
                  <button
                    onClick={() => setShowQuiz((v) => !v)}
                    className="flex items-center gap-1 text-xs font-bold text-indigo-600 hover:text-indigo-800"
                  >
                    {showQuiz ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                    {showQuiz ? "Masquer" : "Afficher le quiz"}
                  </button>
                </div>

                {showQuiz && (
                  <div className="space-y-6">
                    {ragQuiz.map((q, qi) => (
                      <div key={qi} className="bg-slate-50/70 rounded-xl p-4 border border-slate-200">
                        <p className="text-xs font-bold text-slate-900 mb-3">
                          <span className="text-indigo-600 mr-1">Q{qi + 1}.</span> {q.question}
                        </p>
                        <div className="space-y-2">
                          {q.options.map((opt, oi) => {
                            const isSelected = quizAnswers[qi] === oi;
                            const isCorrect  = oi === q.correct_index;
                            let bg = "bg-white border-slate-200 text-slate-700";
                            if (quizChecked) {
                              if (isCorrect)          bg = "bg-emerald-50 border-emerald-400 text-emerald-800 font-bold";
                              else if (isSelected)    bg = "bg-rose-50 border-rose-400 text-rose-700";
                            } else if (isSelected)    bg = "bg-indigo-50 border-indigo-400 text-indigo-800 font-bold";

                            return (
                              <button
                                key={oi}
                                onClick={() => !quizChecked && setQuizAnswers((a) => ({ ...a, [qi]: oi }))}
                                className={`w-full text-left px-3.5 py-2.5 rounded-lg border text-xs transition-all ${bg}`}
                              >
                                <span className="font-bold mr-2">{["A", "B", "C", "D"][oi]}.</span>{opt}
                              </button>
                            );
                          })}
                        </div>
                        {quizChecked && (
                          <div className="mt-2 px-3 py-2 bg-indigo-50 rounded-lg border border-indigo-100">
                            <p className="text-[11px] text-indigo-700 font-semibold">💡 {q.explanation}</p>
                          </div>
                        )}
                      </div>
                    ))}

                    <div className="flex gap-3 pt-2">
                      {!quizChecked ? (
                        <button
                          onClick={() => setQuizChecked(true)}
                          disabled={Object.keys(quizAnswers).length < ragQuiz.length}
                          className="rounded-xl bg-indigo-600 hover:bg-indigo-700 px-4 py-2 text-xs font-bold text-white transition-all disabled:opacity-50"
                        >
                          Vérifier mes réponses
                        </button>
                      ) : (
                        <>
                          <div className="flex-1 bg-emerald-50 border border-emerald-200 rounded-xl px-4 py-2 text-xs font-bold text-emerald-800">
                            Score : {ragQuiz.filter((q, i) => quizAnswers[i] === q.correct_index).length} / {ragQuiz.length} correctes
                          </div>
                          <button
                            onClick={() => { setQuizAnswers({}); setQuizChecked(false); }}
                            className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-bold text-slate-600 hover:bg-slate-50"
                          >
                            <RefreshCcw size={13} className="inline mr-1" /> Réessayer
                          </button>
                        </>
                      )}
                    </div>
                  </div>
                )}
              </Card>
            )}

            {/* Recommandations pédagogiques finales de la séance */}
            {ragRecommendations && (
              <Card title="Recommandations pédagogiques de fin de séance" icon={Sparkles}>
                <div className="text-xs text-slate-700 leading-relaxed whitespace-pre-wrap bg-indigo-50/40 p-4 rounded-xl border border-indigo-100">
                  {ragRecommendations}
                </div>
              </Card>
            )}
          </div>
        )}

        {/* ── 5. LISTE D'ÉMARGEMENT + POINTAGE MANUEL ───────────────────── */}
        {currentSession && (
          <Card title={`Liste d'émargement — ${currentSession.title}`} icon={Users}>

            {/* Pointage manuel */}
            <div className="mb-5 bg-slate-50 p-4 rounded-xl border border-slate-200/80">
              <h5 className="text-xs font-extrabold text-slate-700 uppercase tracking-wider mb-2">Pointage Manuel</h5>
              <div className="flex flex-col sm:flex-row gap-2">
                <input
                  value={manualEmail}
                  onChange={(e) => setManualEmail(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && validateManually()}
                  placeholder="Email de l'étudiant à valider"
                  className="flex-1 rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs focus:border-indigo-500 outline-none"
                />
                <button
                  onClick={validateManually}
                  disabled={manualLoading || !manualEmail.trim()}
                  className="rounded-xl bg-indigo-600 hover:bg-indigo-700 px-4 py-2 text-xs font-bold text-white transition-all disabled:opacity-60 shrink-0"
                >
                  {manualLoading ? "Pointage…" : "Valider"}
                </button>
              </div>
              {manualSuccess && (
                <p className="mt-2 text-xs font-semibold text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-1.5">✅ {manualSuccess}</p>
              )}
            </div>

            {/* Statistiques */}
            <div className="grid grid-cols-3 gap-2 sm:gap-3 mb-5">
              <div className="bg-emerald-50/60 border border-emerald-200 p-3 rounded-xl">
                <span className="text-[11px] font-bold text-emerald-700 uppercase">Présents</span>
                <p className="text-xl font-black text-emerald-800 mt-0.5">{attendees.length}</p>
              </div>
              <div className="bg-slate-100/80 border border-slate-200 p-3 rounded-xl">
                <span className="text-[11px] font-bold text-slate-600 uppercase">Total</span>
                <p className="text-xl font-black text-slate-800 mt-0.5">{Math.max(attendees.length, allStudents.length || attendees.length)}</p>
              </div>
              <div className="bg-indigo-50/60 border border-indigo-200 p-3 rounded-xl">
                <span className="text-[11px] font-bold text-indigo-700 uppercase">Taux</span>
                <p className="text-xl font-black text-indigo-800 mt-0.5">
                  {Math.round((attendees.length / Math.max(1, allStudents.length || attendees.length)) * 100)}%
                </p>
              </div>
            </div>

            {/* Grille étudiants */}
            {attendees.length === 0 ? (
              <p className="text-xs text-slate-400 font-medium py-6 text-center">Aucun étudiant enregistré.</p>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3 max-h-[450px] overflow-y-auto pr-1">
                {attendees.map((a, i) => {
                  const name  = a.student?.full_name || a.full_name || a.student_name || a.student?.email || a.email || "Étudiant";
                  const photo = a.student?.photo_url ? `${getBackendHost()}${a.student.photo_url}` : null;
                  return (
                    <div key={a.id || i} className="flex items-center gap-3 bg-white p-3 rounded-xl border border-slate-200/80 shadow-sm">
                      {photo ? (
                        <button onClick={() => setSelectedPhoto(photo)} className="focus:outline-none shrink-0" title="Agrandir">
                          <img src={photo} alt={name} className="w-10 h-10 rounded-full object-cover border-2 border-indigo-100 shadow-sm hover:scale-105 transition-transform" />
                        </button>
                      ) : (
                        <div className="w-10 h-10 rounded-full bg-gradient-to-br from-indigo-500 to-purple-600 text-white font-black text-xs flex items-center justify-center shadow-sm shrink-0">
                          {name[0].toUpperCase()}
                        </div>
                      )}
                      <div className="flex-1 min-w-0">
                        <p className="text-xs font-bold text-slate-900 truncate">{name}</p>
                        <span className="inline-flex items-center gap-1 text-[10px] font-bold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-md mt-1 border border-emerald-100">
                          <CheckCircle2 size={11} /> Présent
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </Card>
        )}

        {/* ── 6. HISTORIQUE ─────────────────────────────────────────────── */}
        <Card title={`Historique des séances terminées (${endedSessions.length})`} icon={History}>
          {endedSessions.length === 0 ? (
            <p className="text-xs text-slate-400 font-medium py-6 text-center">Aucune séance terminée.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-slate-100 text-slate-600 font-bold border-b">
                    <th className="px-4 py-3 text-left">Titre du cours</th>
                    <th className="px-4 py-3 text-left">Début</th>
                    <th className="px-4 py-3 text-left">Fin</th>
                    <th className="px-4 py-3 text-left">Statut</th>
                    <th className="px-4 py-3 text-left">RAG</th>
                  </tr>
                </thead>
                <tbody>
                  {endedSessions.map((s) => (
                    <tr
                      key={s.id}
                      onClick={() => setSelectedSessionId(s.id)}
                      className={`border-b border-slate-100 hover:bg-slate-50 cursor-pointer ${selectedSessionId === s.id ? "bg-indigo-50/30" : ""}`}
                    >
                      <td className="px-4 py-3 font-bold text-slate-800">{s.title}</td>
                      <td className="px-4 py-3 text-slate-500">{new Date(s.started_at || Date.now()).toLocaleString("fr-FR")}</td>
                      <td className="px-4 py-3 text-slate-500">{s.ended_at ? new Date(s.ended_at).toLocaleString("fr-FR") : "—"}</td>
                      <td className="px-4 py-3"><Badge variant="ended" /></td>
                      <td className="px-4 py-3">
                        {uploadedSessions[s.id] ? (
                          <span className="text-emerald-600 font-bold text-[10px] bg-emerald-50 px-2 py-0.5 rounded-full border border-emerald-200">✓ Cours ingéré</span>
                        ) : (
                          <span className="text-slate-400 text-[10px]">—</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>

      </div>

      {/* Modal Zoom Photo */}
      {selectedPhoto && (
        <div
          className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/70 backdrop-blur-sm p-4"
          onClick={() => setSelectedPhoto(null)}
        >
          <div className="relative max-w-sm w-full bg-white p-3 rounded-2xl shadow-2xl" onClick={(e) => e.stopPropagation()}>
            <button onClick={() => setSelectedPhoto(null)} className="absolute -top-3 -right-3 w-8 h-8 flex items-center justify-center bg-white text-slate-700 rounded-full shadow-lg border border-slate-200 hover:text-indigo-600 transition-colors">
              <X size={16} />
            </button>
            <img src={selectedPhoto} alt="Photo étudiant" className="w-full h-auto rounded-xl object-cover shadow-sm" />
          </div>
        </div>
      )}
    </Layout>
  );
}
