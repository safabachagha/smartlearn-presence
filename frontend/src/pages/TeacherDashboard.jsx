import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle, Zap, Trophy, Sparkles, FileText, Activity,
  UserCheck, Clock, RefreshCcw, TrendingUp, Users, ArrowRight, Loader2
} from "lucide-react";
import { Link } from "react-router-dom";
import Layout from "../components/Layout";
import Card from "../components/Card";
import EngagementTimelineChart from "../components/EngagementTimelineChart";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { api, getBackendHost } from "../lib/api";

// ─── Couleur dynamique du score ──────────────────────────────────────────────
const scoreColor = (s) =>
  s >= 80 ? "#22c55e" : s >= 70 ? "#4ade80" : s >= 60 ? "#f59e0b" : "#ef4444";

const scoreLabel = (s) =>
  s >= 80 ? "Excellent" : s >= 70 ? "Bon" : s >= 60 ? "Moyen" : "Critique";

// ─── Mini KPI Card ────────────────────────────────────────────────────────────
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

// ─── Page Tableau de Bord Enseignant ─────────────────────────────────────────
export default function TeacherDashboard() {
  const { token } = useAuth();
  const toast = useToast();

  const [activeSession, setActiveSession]     = useState(null);
  const [sessionDetail, setSessionDetail]     = useState(null);
  const [engagementStats, setEngagementStats] = useState(null);
  const [timelineData, setTimelineData]       = useState([]);
  const [alertsList, setAlertsList]           = useState([]);
  const [lastUpdate, setLastUpdate]           = useState(null);

  // ── RAG Recommandations ──────────────────────────────────────────────────
  const [ragRecommendations, setRagRecommendations] = useState("");
  const [ragSources, setRagSources]                 = useState([]);
  const [ragLoading, setRagLoading]                 = useState(false);

  // ── Charge la séance active (s'il y en a une) ────────────────────────────
  const loadActive = useCallback(async () => {
    try {
      const data = await api.sessionHistory(token);
      const current = data?.find((s) => s.status === "active") || null;
      setActiveSession(current);
    } catch { /* silencieux */ }
  }, [token]);

  useEffect(() => {
    loadActive();
  }, [loadActive]);

  // ── Polling des métriques en direct (toutes les 5 s) ─────────────────────
  const pollDashboard = useCallback(async () => {
    if (!activeSession) {
      setSessionDetail(null);
      setEngagementStats(null);
      setTimelineData([]);
      setAlertsList([]);
      return;
    }
    try {
      const [detail, stats, timeline, alerts] = await Promise.all([
        api.sessionDetail(activeSession.id, token).catch(() => null),
        api.getEngagementStats(activeSession.id, token).catch(() => null),
        api.getEngagementTimeline(activeSession.id, token).catch(() => []),
        api.getEngagementAlerts(activeSession.id, token).catch(() => []),
      ]);
      if (detail)                  setSessionDetail(detail);
      if (stats)                   setEngagementStats(stats);
      if (Array.isArray(timeline)) setTimelineData(timeline);
      if (Array.isArray(alerts))   setAlertsList(alerts);
      setLastUpdate(new Date());
    } catch { /* silencieux */ }
  }, [activeSession, token]);

  // ── Génération RAG des recommandations (à la demande) ────────────────────
  const generateRagReco = useCallback(async () => {
    if (!activeSession) return;
    setRagLoading(true);
    try {
      const score    = engagementStats?.global_engagement_score ?? 0;
      const presence = engagementStats?.presence_rate ?? (sessionDetail?.attendances?.length > 0 ? 95 : 0);
      const drops    = alertsList.map((a) =>
        a.period_start ? `${a.period_start}–${a.period_end}` : "Période détectée"
      );
      const result = await api.ragRecommendations(
        activeSession.id,
        { presence, score, drop_periods: drops },
        token
      );
      if (result?.recommendations) {
        setRagRecommendations(result.recommendations);
        setRagSources(result.sources_used || []);
      }
    } catch {
      toast.error("Impossible de générer les recommandations (vérifiez la clé Gemini dans .env).");
    } finally { setRagLoading(false); }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeSession, engagementStats, alertsList, token]);

  // ── Auto-chargement des recommandations sauvegardées ──────────────────────
  useEffect(() => {
    if (!activeSession) return;

    // Charger les sauvegardes RAG s'il y en a (sans pilonner l'API Gemini toutes les 15s)
    api.ragSavedArtifacts(activeSession.id, token).then((saved) => {
      if (saved?.recommendations) {
        setRagRecommendations(saved.recommendations);
      }
    }).catch(() => { /* silencieux */ });
  }, [activeSession?.id, token]);

  useEffect(() => {
    pollDashboard();
    const id = setInterval(pollDashboard, 5000);
    return () => clearInterval(id);
  }, [pollDashboard]);

  const attendees    = sessionDetail?.attendances || [];
  const globalScore  = engagementStats?.global_engagement_score ?? 0;
  const presenceRate = engagementStats?.presence_rate ?? (attendees.length > 0 ? 95 : 0);

  return (
    <Layout title="Espace enseignant" breadcrumb="Tableau de bord">
      <div className="space-y-6">

        {/* ── Bannière : Aucune séance active ──────────────────────────────── */}
        {!activeSession && (
          <div className="rounded-2xl border border-indigo-100 bg-indigo-50/60 p-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
            <div>
              <h3 className="text-sm font-extrabold text-indigo-900">Aucun cours n'est actuellement en direct</h3>
              <p className="text-xs text-indigo-700 mt-1">
                Rendez-vous dans <b>Gestion des séances</b> pour créer ou lancer un cours et activer le suivi en temps réel.
              </p>
            </div>
            <Link
              to="/seances"
              className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 text-xs font-bold transition-all shadow-sm whitespace-nowrap"
            >
              Gérer les séances <ArrowRight size={14} />
            </Link>
          </div>
        )}

        {/* ── Entête séance active ─────────────────────────────────────────── */}
        {activeSession && (
          <div className="rounded-2xl bg-gradient-to-r from-emerald-50 to-teal-50 border border-emerald-200 p-4 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-emerald-100 text-emerald-600 flex items-center justify-center">
                <Activity size={20} />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="text-sm font-extrabold text-emerald-900">{activeSession.title}</h3>
                  <span className="text-[10px] font-extrabold text-emerald-700 bg-emerald-200 px-2 py-0.5 rounded-full animate-pulse">● En direct</span>
                </div>
                <p className="text-[11px] text-emerald-700 mt-0.5">
                  {attendees.length} étudiant(s) présent(s)
                  {lastUpdate && ` · Mis à jour à ${lastUpdate.toLocaleTimeString("fr-FR")}`}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={pollDashboard}
                className="p-2 rounded-xl border border-emerald-200 text-emerald-600 hover:bg-emerald-100 transition-colors"
                title="Rafraîchir maintenant"
              >
                <RefreshCcw size={15} />
              </button>
              <Link
                to="/seances"
                className="inline-flex items-center gap-2 rounded-xl border border-emerald-300 bg-white text-emerald-700 px-3 py-2 text-xs font-bold transition-all hover:bg-emerald-50"
              >
                Gérer <ArrowRight size={13} />
              </Link>
            </div>
          </div>
        )}

        {/* ══ 1. KPI ROW : 4 MÉTRIQUES GLOBALES ══════════════════════════════ */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <KpiCard
            label="Taux de présence"
            value={`${presenceRate}%`}
            icon={UserCheck}
            color="#22c55e"
            sub={`${attendees.length} étudiant(s) enregistré(s)`}
          />
          <KpiCard
            label="Score engagement classe"
            value={activeSession ? `${globalScore.toFixed(1)} / 100` : "—"}
            icon={Zap}
            color={activeSession ? scoreColor(globalScore) : "#94a3b8"}
            sub={activeSession ? scoreLabel(globalScore) : "Aucune séance active"}
          />
          <KpiCard
            label="Alertes actives"
            value={alertsList.length}
            icon={AlertTriangle}
            color={alertsList.length > 0 ? "#ef4444" : "#94a3b8"}
            sub={alertsList.length > 0 ? "Décrochages détectés" : "Aucun décrochage"}
          />
          <KpiCard
            label="Durée séance"
            value={activeSession ? "En direct" : "En attente"}
            icon={Clock}
            color="#6366f1"
            sub={activeSession
              ? `Lancée à ${new Date(activeSession.started_at || Date.now()).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })}`
              : "Aucune séance en cours"}
          />
        </div>

        {/* ══ 2. COURBE TEMPORELLE + ALERTES + RECOMMANDATIONS ═══════════════ */}
        <div className="grid grid-cols-1 lg:grid-cols-[1.65fr_1fr] gap-6">

          {/* Courbe Temporelle de l'engagement classe */}
          <EngagementTimelineChart data={timelineData} height={280} />

          {/* Alertes & Recommandations */}
          <div className="flex flex-col gap-4">

            {/* Alertes baisse d'attention */}
            <div className="rounded-2xl border border-rose-100 bg-rose-50/50 p-4 shadow-sm">
              <h4 className="text-xs font-extrabold text-rose-900 uppercase tracking-wider flex items-center gap-2 mb-3">
                <AlertTriangle size={15} className="text-rose-600" />
                Alertes d'attention (&lt;60% pendant 5 min)
              </h4>
              {alertsList.length === 0 ? (
                <p className="text-xs text-slate-500 py-2">✅ Aucun décrochage prolongé détecté.</p>
              ) : (
                <div className="space-y-2 max-h-40 overflow-y-auto pr-1">
                  {alertsList.map((al) => (
                    <div key={al.id} className="flex items-center justify-between bg-white p-2.5 rounded-xl border border-rose-200 shadow-sm text-xs">
                      <span className="font-bold text-slate-900 truncate flex-1 mr-2">{al.student_name || "Étudiant"}</span>
                      <span className="font-bold text-rose-600 bg-rose-100 px-2 py-0.5 rounded-md shrink-0">{al.average_score}%</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Recommandations RAG pédagogiques */}
            <div className="rounded-2xl border border-indigo-100 bg-gradient-to-br from-indigo-50/50 to-purple-50/30 p-4 shadow-sm flex-1 flex flex-col">
              <div className="flex items-center justify-between mb-3">
                <h4 className="text-xs font-extrabold text-indigo-900 uppercase tracking-wider flex items-center gap-2">
                  <Sparkles size={15} className="text-indigo-600" />
                  Recommandations pédagogiques
                </h4>
                <button
                  onClick={generateRagReco}
                  disabled={ragLoading || !activeSession}
                  className="flex items-center gap-1 text-[10px] font-bold bg-indigo-600 hover:bg-indigo-700 text-white px-2.5 py-1.5 rounded-lg transition-all disabled:opacity-50"
                  title={!activeSession ? "Lancez une séance d'abord" : "Générer depuis la base pédagogique"}
                >
                  {ragLoading ? <Loader2 size={11} className="animate-spin" /> : <Sparkles size={11} />}
                  {ragLoading ? "Génération…" : "Générer"}
                </button>
              </div>

              {ragLoading && (
                <div className="flex-1 flex items-center justify-center py-4">
                  <div className="flex flex-col items-center gap-2">
                    <Loader2 size={20} className="animate-spin text-indigo-500" />
                    <p className="text-[11px] text-indigo-600 font-medium">Interrogation de la base pédagogique…</p>
                  </div>
                </div>
              )}

              {!ragLoading && !ragRecommendations && (
                <p className="text-xs text-slate-500 leading-relaxed">
                  Cliquez sur <strong>Générer</strong> pour obtenir des recommandations pédagogiques
                  basées sur l'engagement actuel de la classe.
                </p>
              )}

              {!ragLoading && ragRecommendations && (
                <div className="flex-1 overflow-y-auto space-y-2">
                  <div className="text-xs text-slate-700 leading-relaxed whitespace-pre-wrap bg-white/80 p-3 rounded-xl border border-indigo-100">
                    {ragRecommendations}
                  </div>
                  <button
                    onClick={generateRagReco}
                    className="mt-2 text-[10px] font-bold text-indigo-500 hover:text-indigo-700 flex items-center gap-1"
                  >
                    <RefreshCcw size={10} /> Actualiser
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* ══ 3. ÉTUDIANTS PRÉSENTS (Grille 40+ étudiants avec photos) ═══════ */}
        <Card title={`Étudiants présents en direct (${attendees.length})`} icon={Users}>
          {attendees.length === 0 ? (
            <div className="py-10 text-center">
              <p className="text-xs text-slate-400">
                {activeSession
                  ? "En attente que les étudiants rejoignent la séance…"
                  : "Lancez une séance dans « Gestion des séances » pour voir les présences ici."}
              </p>
              {!activeSession && (
                <Link
                  to="/seances"
                  className="inline-flex items-center gap-2 mt-3 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 text-xs font-bold transition-all"
                >
                  Gérer les séances <ArrowRight size={13} />
                </Link>
              )}
            </div>
          ) : (
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-3 max-h-[380px] overflow-y-auto pr-1">
              {attendees.map((a, i) => {
                const name = a.student?.full_name || a.full_name || a.student_name || a.student?.email || a.email || "Étudiant";
                const photo = a.student?.photo_url ? `${getBackendHost()}${a.student.photo_url}` : null;
                const score = typeof a.engagement_score === "number" ? Math.round(a.engagement_score) : null;
                const color = score !== null ? scoreColor(score) : "#94a3b8";

                return (
                  <div
                    key={a.id || i}
                    className="flex flex-col items-center gap-2 bg-white p-3 rounded-xl border border-slate-200/80 shadow-sm text-center"
                  >
                    {photo ? (
                      <img
                        src={photo}
                        alt={name}
                        className="w-12 h-12 rounded-full object-cover border-2 border-indigo-100 shadow-sm"
                      />
                    ) : (
                      <div className="w-12 h-12 rounded-full bg-gradient-to-br from-indigo-500 to-purple-600 text-white font-black text-sm flex items-center justify-center shadow-sm">
                        {name[0].toUpperCase()}
                      </div>
                    )}
                    <p className="text-[11px] font-bold text-slate-900 w-full truncate">{name}</p>
                    {score !== null && (
                      <span
                        className="text-[10px] font-extrabold px-2 py-0.5 rounded-full"
                        style={{ backgroundColor: `${color}20`, color }}
                      >
                        {score}%
                      </span>
                    )}
                    <span className="text-[9px] font-semibold text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded-full border border-emerald-100">
                      ● Présent
                    </span>
                  </div>
                );
              })}
            </div>
          )}
        </Card>

        {/* ══ 4. RÉSUMÉ DE LA SÉANCE ══════════════════════════════════════════ */}
        <Card title="Résumé de la séance en cours" icon={FileText}>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs text-slate-700">
            <div className="bg-slate-50 p-3.5 rounded-xl border border-slate-200/60">
              <span className="text-slate-400 font-bold uppercase text-[10px]">Pic de concentration</span>
              <p className="text-sm font-bold text-slate-900 mt-1">Premières 30 minutes</p>
              <p className="text-[11px] text-slate-500 mt-0.5">Taux de présence et d'attention optimal</p>
            </div>
            <div className="bg-slate-50 p-3.5 rounded-xl border border-slate-200/60">
              <span className="text-slate-400 font-bold uppercase text-[10px]">Bilan de participation</span>
              <p className="text-sm font-bold text-slate-900 mt-1">{attendees.length} participant(s)</p>
              <p className="text-[11px] text-slate-500 mt-0.5">Présences validées par reconnaissance faciale</p>
            </div>
            <div className="bg-slate-50 p-3.5 rounded-xl border border-slate-200/60">
              <span className="text-slate-400 font-bold uppercase text-[10px]">Appréciation globale</span>
              <p className="text-sm font-bold mt-1" style={{ color: activeSession ? scoreColor(globalScore) : "#94a3b8" }}>
                {activeSession
                  ? (globalScore >= 70 ? "Séance très satisfaisante" : "Séance à renforcer")
                  : "En attente de séance"}
              </p>
              <p className="text-[11px] text-slate-500 mt-0.5">
                {activeSession ? `Score moyen : ${globalScore.toFixed(1)}/100` : "Aucune séance active"}
              </p>
            </div>
          </div>
        </Card>

      </div>
    </Layout>
  );
}
