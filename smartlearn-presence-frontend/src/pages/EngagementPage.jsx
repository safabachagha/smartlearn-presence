import { useEffect, useState } from "react";
import {
  Activity,
  TrendingUp,
  Trophy,
  Info,
} from "lucide-react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import Layout from "../components/Layout";
import Card from "../components/Card";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";

// Jeu de données de démonstration utilisé uniquement tant que le backend
// n'expose pas encore /engagement/me et /engagement/class — clairement
// signalé à l'écran pour ne jamais laisser croire à des données réelles.
const DEMO_STUDENT = {
  average: 78,
  trend: "+6",
  rank: 5,
  classSize: 35,
  history: [
    { session: "S1", score: 62 },
    { session: "S2", score: 68 },
    { session: "S3", score: 71 },
    { session: "S4", score: 75 },
    { session: "S5", score: 78 },
    { session: "S6", score: 82 },
  ],
};

const DEMO_CLASS = {
  average: 74,
  sessions: [
    { session: "S1", moyenne: 66 },
    { session: "S2", moyenne: 70 },
    { session: "S3", moyenne: 69 },
    { session: "S4", moyenne: 73 },
    { session: "S5", moyenne: 75 },
    { session: "S6", moyenne: 74 },
  ],
  ranking: [
    { name: "Yassine B.", score: 91 },
    { name: "Meher J.", score: 88 },
    { name: "Amal T.", score: 84 },
    { name: "Sami R.", score: 79 },
    { name: "Nour K.", score: 75 },
  ],
};

function DemoBanner() {
  return (
    <div className="flex items-start gap-2.5 rounded-lg bg-info-bg text-info-text px-4 py-3 text-[13px] mb-6">
      <Info size={16} className="mt-0.5 shrink-0" />
      <p>
        Données de démonstration — ce tableau de bord s'alimentera automatiquement dès que le
        module d'analyse d'engagement (<code>/engagement</code>) sera branché côté backend.
      </p>
    </div>
  );
}

export default function EngagementPage() {
  const { user, token } = useAuth();
  const isTeacher = user?.role === "teacher";
  const [data, setData] = useState(null);
  const [isDemo, setIsDemo] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const d = isTeacher ? await api.classEngagement(token) : await api.myEngagement(token);
        setData(d);
        setIsDemo(false);
      } catch {
        setData(isTeacher ? DEMO_CLASS : DEMO_STUDENT);
        setIsDemo(true);
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isTeacher]);

  if (!data) {
    return (
      <Layout title={isTeacher ? "Engagement de la classe" : "Mon engagement"} breadcrumb="Engagement">
        <div className="h-48 rounded-xl border border-line dark:border-darkline bg-sidebar/60 dark:bg-darksurface animate-pulse" />
      </Layout>
    );
  }

  return (
    <Layout
      title={isTeacher ? "Engagement de la classe" : "Mon engagement"}
      breadcrumb="Engagement"
    >
      {isDemo && <DemoBanner />}
      {isTeacher ? <TeacherView data={data} /> : <StudentView data={data} />}
    </Layout>
  );
}

function StudentView({ data }) {
  return (
    <div className="grid lg:grid-cols-[1fr_1.3fr] gap-6">
      <Card>
        <div className="flex items-center gap-2 text-primary font-extrabold text-sm mb-1">
          <Trophy size={16} /> Classement
        </div>
        <p className="text-4xl font-extrabold text-ink dark:text-white">
          {data.rank}
          <span className="text-lg text-muted font-semibold"> / {data.classSize}</span>
        </p>
        <span className="mt-2 inline-block rounded-full bg-success-bg text-success-text px-3 py-1 text-xs font-bold">
          Bien
        </span>
        <p className="mt-2 text-[12px] text-muted">
          Top {Math.round((data.rank / data.classSize) * 100)}% de la classe
        </p>
        <div className="mt-6 pt-5 border-t border-line dark:border-darkline space-y-3">
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-2 text-[13px] text-muted">
              <Activity size={15} className="text-primary" /> Score moyen
            </span>
            <span className="font-bold text-ink dark:text-white">{data.average}/100</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-2 text-[13px] text-muted">
              <TrendingUp size={15} className="text-success" /> Évolution
            </span>
            <span className="font-bold text-success-text">{data.trend} pts</span>
          </div>
        </div>
      </Card>

      <Card title="Évolution de votre engagement" icon={TrendingUp}>
        <ResponsiveContainer width="100%" height={240}>
          <LineChart data={data.history} margin={{ left: -20, right: 10 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#E8E8E8" vertical={false} />
            <XAxis dataKey="session" tick={{ fontSize: 12, fill: "#6B7280" }} axisLine={false} tickLine={false} />
            <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: "#6B7280" }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={{ borderRadius: 8, borderColor: "#E8E8E8", fontSize: 13 }} />
            <Line type="monotone" dataKey="score" stroke="#E31E24" strokeWidth={2.5} dot={{ r: 4 }} activeDot={{ r: 6 }} />
          </LineChart>
        </ResponsiveContainer>
      </Card>
    </div>
  );
}

function TeacherView({ data }) {
  return (
    <div className="grid lg:grid-cols-[1.3fr_1fr] gap-6">
      <Card title="Moyenne d'engagement par séance" icon={Activity}>
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={data.sessions} margin={{ left: -20, right: 10 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#E8E8E8" vertical={false} />
            <XAxis dataKey="session" tick={{ fontSize: 12, fill: "#6B7280" }} axisLine={false} tickLine={false} />
            <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: "#6B7280" }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={{ borderRadius: 8, borderColor: "#E8E8E8", fontSize: 13 }} />
            <Bar dataKey="moyenne" fill="#E31E24" radius={[6, 6, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </Card>

      <Card title="Classement de la classe" icon={Trophy}>
        <ul className="space-y-2.5">
          {data.ranking.map((s, i) => (
            <li key={s.name} className="flex items-center gap-3">
              <span className="flex h-6 w-6 items-center justify-center rounded-full bg-primary-light text-primary text-[12px] font-extrabold shrink-0">
                {i + 1}
              </span>
              <span className="flex-1 text-[13px] font-medium text-ink dark:text-white truncate">
                {s.name}
              </span>
              <span className="text-[13px] font-bold text-primary">{s.score}%</span>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
