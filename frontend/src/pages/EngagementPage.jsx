import { useEffect, useState, useRef } from "react";
import {
  Activity, TrendingUp, Trophy, Info, Users,
  Eye, Smile, AlertOctagon, CheckCircle2, Clock,
  RefreshCw, Zap, Sparkles,
} from "lucide-react";
import {
  ResponsiveContainer, LineChart, Line, AreaChart, Area,
  BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid,
  ReferenceLine, Cell,
} from "recharts";
import Layout from "../components/Layout";
import Card from "../components/Card";
import EngagementWebcamTracker from "../components/EngagementWebcamTracker";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";

// ─── Données de démo ──────────────────────────────────────────────────────────
const DEMO_STUDENT = {
  average: 78, trend: "+6", rank: 5, classSize: 35,
  history: [
    { session: "S1", score: 62 }, { session: "S2", score: 68 },
    { session: "S3", score: 71 }, { session: "S4", score: 75 },
    { session: "S5", score: 78 }, { session: "S6", score: 82 },
  ],
};
const DEMO_CLASS = {
  average: 74,
  sessions: [
    { session: "S1", moyenne: 66 }, { session: "S2", moyenne: 70 },
    { session: "S3", moyenne: 69 }, { session: "S4", moyenne: 73 },
    { session: "S5", moyenne: 75 }, { session: "S6", moyenne: 74 },
  ],
  ranking: [
    { name: "Yassine B.", score: 91 }, { name: "Meher J.", score: 88 },
    { name: "Amal T.", score: 84 }, { name: "Sami R.", score: 79 },
    { name: "Nour K.", score: 75 },
  ],
};

// ─── Utilitaires couleur (4 niveaux d'engagement) ──────────────────────────────────────────────
function scoreColor(s) {
  if (s >= 80) return "#22c55e";  // Excellent
  if (s >= 70) return "#4ade80";  // Bon
  if (s >= 60) return "#f59e0b";  // Moyen
  if (s >= 40) return "#f97316";  // Faible
  return "#ef4444";               // Critique
}

function scoreLabel(s) {
  if (s >= 80) return "Excellent 🟢";
  if (s >= 70) return "Bon 🟢";
  if (s >= 60) return "Moyen 🟡";
  if (s >= 40) return "Faible 🟠";
  return "Critique 🔴";
}

// ─── Tooltip personnalisé ─────────────────────────────────
function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  const val = payload[0].value;
  return (
    <div className="bg-white border border-line rounded-xl px-3 py-2.5 shadow-xl text-[12px]">
      <p className="font-bold text-ink mb-1">{label}</p>
      {payload.map((p, i) => (
        <p key={i} style={{ color: p.color || p.stroke }} className="font-semibold">
          {p.name} : {typeof p.value === "number" ? `${p.value.toFixed(1)}%` : p.value}
        </p>
      ))}
      {val !== undefined && val >= 60 && val < 67 && (
        <p className="text-amber-500 text-[11px] mt-1 font-bold">⚠️ Proche du seuil critique (60%)</p>
      )}
      {val !== undefined && val < 60 && (
        <p className="text-red-500 text-[11px] mt-1 font-bold">🔴 Sous le seuil critique (60%)</p>
      )}
    </div>
  );
}

// ─── Bannière démo ────────────────────────────────────────────────────────────
function DemoBanner() {
  return (
    <div className="flex items-start gap-2.5 rounded-xl bg-blue-50 border border-blue-200 text-blue-700 px-4 py-3 text-[13px] mb-6">
      <Info size={16} className="mt-0.5 shrink-0" />
      <p>
        Données de démonstration — ce tableau s'alimentera automatiquement dès que des séances
        avec analyse d'engagement seront enregistrées côté backend.
      </p>
    </div>
  );
}

// ─── Composant principal ──────────────────────────────────────────────────────
export default function EngagementPage() {
  const { user, token } = useAuth();
  const isTeacher = user?.role === "teacher";
  const [data, setData] = useState(null);
  const [isDemo, setIsDemo] = useState(false);
  const [lastUpdate, setLastUpdate] = useState(null);
  const [activeSession, setActiveSession] = useState(null);

  const fetchData = async () => {
    try {
      const d = isTeacher ? await api.classEngagement(token) : await api.myEngagement(token);
      setData(d);
      setIsDemo(false);
      setLastUpdate(new Date());
    } catch {
      setData(isTeacher ? DEMO_CLASS : DEMO_STUDENT);
      setIsDemo(true);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 15000);
    return () => clearInterval(interval);
  }, [isTeacher]);

  useEffect(() => {
    if (isTeacher || !token) return;
    const checkActive = async () => {
      try {
        const sessions = await api.activeSessions(token);
        if (Array.isArray(sessions) && sessions.length > 0) {
          setActiveSession(sessions[0]);
        } else {
          setActiveSession(null);
        }
      } catch {
        setActiveSession(null);
      }
    };
    checkActive();
    const interval = setInterval(checkActive, 10000);
    return () => clearInterval(interval);
  }, [isTeacher, token]);

  if (!data) {
    return (
      <Layout title={isTeacher ? "Engagement de la classe" : "Mon engagement"} breadcrumb="Engagement">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-52 rounded-2xl bg-sidebar/60 animate-pulse" />
          ))}
        </div>
      </Layout>
    );
  }

  return (
    <Layout title={isTeacher ? "Engagement de la classe" : "Mon engagement"} breadcrumb="Engagement">
      {/* Barre de statut */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          {!isDemo && (
            <span className="flex items-center gap-1.5 text-[12px] text-green-600 font-semibold">
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75" />
                <span className="relative inline-flex rounded-full h-2 w-2 bg-green-500" />
              </span>
              Données en direct · Rafraîchissement auto toutes les 15s
            </span>
          )}
        </div>
        <div className="flex items-center gap-3">
          {lastUpdate && (
            <span className="text-[11px] text-muted flex items-center gap-1">
              <Clock size={11} /> Mis à jour à {lastUpdate.toLocaleTimeString("fr-FR")}
            </span>
          )}
          <button
            onClick={fetchData}
            className="flex items-center gap-1.5 rounded-lg border border-line px-3 py-1.5 text-[12px] font-semibold text-muted hover:text-primary hover:border-primary transition-colors"
          >
            <RefreshCw size={12} /> Rafraîchir
          </button>
        </div>
      </div>

      {isDemo && <DemoBanner />}
      {isTeacher ? (
        <TeacherView data={data} token={token} />
      ) : (
        <StudentView data={data} activeSession={activeSession} token={token} />
      )}
    </Layout>
  );
}

// ─── Vue Enseignant ───────────────────────────────────────────────────────────
function TeacherView({ data, token }) {
  const [alerts, setAlerts] = useState([]);

  // Chercher les alertes de la session la plus récente
  useEffect(() => {
    const fetchAlerts = async () => {
      try {
        // S'il y a une session dans les données, on récupère les alertes
        if (data?.sessions?.length > 0) {
          // On utilise les alertes globales via l'API class pour l'instant
        }
      } catch { /* silencieux */ }
    };
    fetchAlerts();
  }, [data, token]);

  const avgScore   = data?.average ?? 0;
  const ranking    = data?.ranking ?? [];
  const highRate   = data?.high_engagement_rate ?? 0;

  return (
    <div className="flex flex-col gap-6">
      {/* KPI Cards — Métriques d'engagement */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          label="Score moyen classe"
          value={`${avgScore.toFixed(1)}%`}
          icon={Activity}
          color={scoreColor(avgScore)}
          badge={scoreLabel(avgScore)}
        />
        <KpiCard
          label="Étudiants ≥ Moyen (60%+)"
          value={`${highRate.toFixed(0)}%`}
          icon={Zap}
          color="#f59e0b"
          badge="score ≥ 60"
        />
        <KpiCard
          label="Meilleur score"
          value={ranking[0] ? `${ranking[0].score}%` : "—"}
          icon={Trophy}
          color="#f59e0b"
          badge={ranking[0]?.name?.split(" ")[0] ?? ""}
        />
        <KpiCard
          label="Alertes actives"
          value={alerts.filter((a) => a.is_active).length || 0}
          icon={AlertOctagon}
          color="#ef4444"
          badge="critiques"
        />
      </div>

      {/* Graphe évolution + classement */}
      <div className="grid lg:grid-cols-[1.5fr_1fr] gap-6">
        {/* Area chart avec gradient dynamique */}
        <Card title="Évolution de l'engagement par séance" icon={TrendingUp}>
          <ResponsiveContainer width="100%" height={260}>
            <AreaChart data={data.sessions} margin={{ left: -10, right: 15, top: 10, bottom: 5 }}>
              <defs>
                <linearGradient id="engagementGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#6366f1" stopOpacity={0.35} />
                  <stop offset="50%" stopColor="#f59e0b" stopOpacity={0.15} />
                  <stop offset="95%" stopColor="#ef4444" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#F3F4F6" vertical={false} />
              <XAxis dataKey="session" tick={{ fontSize: 12, fill: "#6B7280" }} axisLine={false} tickLine={false} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: "#6B7280" }} axisLine={false} tickLine={false} />
              <Tooltip content={<CustomTooltip />} />
              {/* Lignes de référence selon l'échelle correcte */}
              <ReferenceLine y={80} stroke="#22c55e" strokeDasharray="5 3" strokeWidth={1}
                label={{ value: "Excellent", fill: "#22c55e", fontSize: 10, position: "right" }} />
              <ReferenceLine y={70} stroke="#4ade80" strokeDasharray="5 3" strokeWidth={1}
                label={{ value: "Bon", fill: "#4ade80", fontSize: 10, position: "right" }} />
              <ReferenceLine y={60} stroke="#ef4444" strokeDasharray="8 3" strokeWidth={2}
                label={{ value: "Seuil alerte 60%", fill: "#ef4444", fontSize: 11, position: "insideTopLeft" }} />
              <ReferenceLine y={40} stroke="#f97316" strokeDasharray="5 3" strokeWidth={1}
                label={{ value: "Faible", fill: "#f97316", fontSize: 10, position: "right" }} />
              <Area
                type="monotone" dataKey="moyenne" name="Engagement"
                stroke="#6366f1" strokeWidth={2.5}
                fill="url(#engagementGrad)"
                dot={{ r: 5, fill: "#6366f1", strokeWidth: 2, stroke: "#fff" }}
                activeDot={{ r: 7, fill: "#6366f1" }}
                isAnimationActive animationDuration={800}
              />
            </AreaChart>
          </ResponsiveContainer>
          <p className="text-[11px] text-muted text-center mt-1">
            🟢 Excellent (≥80%) · 🟢 Bon (≥70%) · 🟡 Moyen (≥60%) · 🟠 Faible (≥40%) · 🔴 Critique
          </p>
        </Card>

        {/* Classement avec médailles */}
        <Card title="Classement de la classe" icon={Trophy}>
          <div className="flex items-center gap-2 mb-4 rounded-lg px-3 py-2 border"
            style={{ borderColor: scoreColor(avgScore) + "40", backgroundColor: scoreColor(avgScore) + "10" }}>
            <Activity size={13} style={{ color: scoreColor(avgScore) }} />
            <span className="text-[12px] font-bold" style={{ color: scoreColor(avgScore) }}>
              Niveau moyen : {scoreLabel(avgScore).replace(/\s*[🟢🟡🟠🔴]/, "")}
            </span>
          </div>
          <ul className="space-y-2.5">
            {ranking.map((s, i) => (
              <li key={s.name} className="flex items-center gap-3">
                <span className={`flex h-7 w-7 items-center justify-center rounded-full text-[12px] font-extrabold shrink-0 ${
                  i === 0 ? "bg-amber-100 text-amber-700" :
                  i === 1 ? "bg-gray-100 text-gray-600" :
                  i === 2 ? "bg-orange-100 text-orange-600" :
                  "bg-primary-light text-primary"
                }`}>
                  {i === 0 ? "🥇" : i === 1 ? "🥈" : i === 2 ? "🥉" : i + 1}
                </span>
                <span className="flex-1 text-[13px] font-medium text-ink truncate">{s.name}</span>
                <div className="flex items-center gap-2">
                  <div className="w-16 h-1.5 rounded-full bg-gray-100 overflow-hidden">
                    <div
                      className="h-full rounded-full transition-all duration-700"
                      style={{ width: `${s.score}%`, backgroundColor: scoreColor(s.score) }}
                    />
                  </div>
                  <span className="text-[13px] font-bold w-12 text-right" style={{ color: scoreColor(s.score) }}>
                    {s.score}%
                  </span>
                </div>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      {/* Bar chart par séance avec couleurs par niveau */}
      {data.sessions?.length > 0 && (
        <Card title="Distribution des scores par séance" icon={Activity}>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={data.sessions} margin={{ left: -10, right: 15, top: 10, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#F3F4F6" vertical={false} />
              <XAxis dataKey="session" tick={{ fontSize: 12, fill: "#6B7280" }} axisLine={false} tickLine={false} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: "#6B7280" }} axisLine={false} tickLine={false} />
              <Tooltip content={<CustomTooltip />} />
              <ReferenceLine y={60} stroke="#ef4444" strokeDasharray="5 3" strokeWidth={1.5} />
              <Bar dataKey="moyenne" name="Moyenne" radius={[8, 8, 0, 0]} isAnimationActive animationDuration={600}>
                {data.sessions.map((entry, index) => (
                  <Cell key={index} fill={scoreColor(entry.moyenne)} fillOpacity={0.85} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
          <p className="text-[11px] text-muted mt-2 text-center">
            🟢 Excellent (≥80%) · 🟢 Bon (≥70%) · 🟡 Moyen (≥60%) · 🟠 Faible (≥40%) · 🔴 Critique · Ligne rouge = seuil 60%
          </p>
        </Card>
      )}
    </div>
  );
}

// ─── Vue Étudiant Redesign ───────────────────────────────────────────────────
function StudentView({ data, activeSession, token }) {
  const avgScore = data?.average ?? 0;
  const [liveHistory, setLiveHistory] = useState([]);

  // Préparation de la courbe pour l'historique général (hors direct)
  const rawHistory = data?.history || [];
  const formattedHistory = rawHistory.length === 0
    ? [
        { session: "Début", score: Math.max(50, avgScore - 10) },
        { session: "Milieu", score: avgScore },
        { session: "Actuel", score: Math.min(100, avgScore + 5) }
      ]
    : rawHistory;

  // Données dynamiques pour le graphique : si un cours est en direct avec webcam active,
  // on affiche le fil des mesures réelles reçues toutes les 5 secondes !
  const displayChartData = (activeSession && liveHistory.length > 0)
    ? liveHistory.map((h, i) => {
        const secsAgo = (liveHistory.length - 1 - i) * 5;
        return {
          session: secsAgo === 0 ? "Maintenant" : `-${secsAgo}s`,
          score: parseFloat((h.score ?? 0).toFixed(1))
        };
      })
    : formattedHistory;

  return (
    <div className="flex flex-col gap-6">
      {/* Suivi d'engagement en direct si une séance est en cours */}
      {activeSession && (
        <Card title={`Suivi d'engagement en direct — ${activeSession.title || "Cours en cours"}`} icon={Activity}>
          <EngagementWebcamTracker
            sessionId={activeSession.id}
            token={token}
            onHistoryChange={setLiveHistory}
          />
        </Card>
      )}

      {/* KPI Cards — Métriques synthétiques */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <KpiCard
          label="Score Moyen Global"
          value={`${avgScore.toFixed(1)} / 100`}
          icon={Zap}
          color={scoreColor(avgScore)}
          badge={scoreLabel(avgScore)}
        />
        <KpiCard
          label="Rang dans la classe"
          value={`${data.rank ?? 1} / ${data.classSize ?? 1}`}
          icon={Trophy}
          color="#f59e0b"
          badge={`Top ${Math.round(((data.rank ?? 1) / (data.classSize || 1)) * 100)}%`}
        />
        <KpiCard
          label="Tendance & Stabilité"
          value={scoreLabel(avgScore).replace(/\s*[🟢🟡🟠🔴]/g, "")}
          icon={Activity}
          color={scoreColor(avgScore)}
          badge={data.trend ? `${data.trend} pts` : "Stable"}
        />
      </div>

      {/* Graphique Dynamique d'Évolution (En direct pendant les cours) */}
      <Card
        title={activeSession && liveHistory.length > 0
          ? "Évolution de votre niveau d'engagement (En direct · Mise à jour 5s)"
          : "Évolution de votre niveau d'engagement"}
        icon={TrendingUp}
      >
        <div className="pt-2">
          <ResponsiveContainer width="100%" height={270}>
            <AreaChart data={displayChartData} margin={{ left: -15, right: 20, top: 15, bottom: 5 }}>
              <defs>
                <linearGradient id="studentGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#6366f1" stopOpacity={0.4} />
                  <stop offset="50%" stopColor="#22c55e" stopOpacity={0.15} />
                  <stop offset="95%" stopColor="#6366f1" stopOpacity={0.0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#F1F5F9" vertical={false} />
              <XAxis dataKey="session" tick={{ fontSize: 11, fill: "#64748B", fontWeight: 600 }} axisLine={false} tickLine={false} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "#64748B" }} axisLine={false} tickLine={false} />
              <Tooltip content={<CustomTooltip />} />
              
              <ReferenceLine y={80} stroke="#22c55e" strokeDasharray="4 3" strokeWidth={1}
                label={{ value: "Excellent (80%)", fill: "#22c55e", fontSize: 10, position: "right" }} />
              <ReferenceLine y={70} stroke="#4ade80" strokeDasharray="4 3" strokeWidth={1}
                label={{ value: "Bon (70%)", fill: "#4ade80", fontSize: 10, position: "right" }} />
              <ReferenceLine y={60} stroke="#ef4444" strokeDasharray="6 3" strokeWidth={1.5}
                label={{ value: "Seuil Alerte (60%)", fill: "#ef4444", fontSize: 10, position: "insideTopLeft" }} />
              
              <Area
                type="monotone" dataKey="score" name="Score Engagement"
                stroke="#6366f1" strokeWidth={3}
                fill="url(#studentGrad)"
                dot={{ r: 4, fill: "#6366f1", stroke: "#ffffff", strokeWidth: 2 }}
                activeDot={{ r: 7, stroke: "#6366f1", strokeWidth: 3, fill: "#ffffff" }}
                isAnimationActive animationDuration={500}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </Card>
    </div>
  );
}

// ─── KPI Card ─────────────────────────────────────────────────────────────────
function KpiCard({ label, value, icon: Icon, color, badge }) {
  return (
    <div className="rounded-2xl border border-line bg-white px-5 py-4 shadow-sm hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between mb-3">
        <div className="h-9 w-9 rounded-xl flex items-center justify-center" style={{ backgroundColor: `${color}18` }}>
          <Icon size={18} style={{ color }} />
        </div>
        {badge && (
          <span className="text-[11px] font-bold px-2 py-0.5 rounded-full border" style={{
            color, borderColor: `${color}40`, backgroundColor: `${color}10`
          }}>
            {badge}
          </span>
        )}
      </div>
      <p className="text-2xl font-extrabold text-ink">{value}</p>
      <p className="text-[12px] text-muted mt-0.5 font-medium">{label}</p>
    </div>
  );
}

// ─── Métrique détaillée ───────────────────────────────────────────────────────
function MetricDetailCard({ label, value, icon: Icon, color }) {
  const pct = Math.round(Math.min(100, Math.max(0, value)));
  return (
    <div className="rounded-2xl border border-line bg-white px-5 py-4 shadow-sm">
      <div className="flex items-center gap-2 mb-3">
        <Icon size={15} style={{ color }} />
        <span className="text-[13px] font-semibold text-ink">{label}</span>
      </div>
      <p className="text-2xl font-extrabold mb-3" style={{ color }}>{pct}%</p>
      <div className="h-2.5 rounded-full bg-gray-100 overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-1000 ease-out"
          style={{ width: `${pct}%`, backgroundColor: color }}
        />
      </div>
    </div>
  );
}
