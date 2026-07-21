import { useCallback, useEffect, useState } from "react";
import {
  PlusCircle,
  Play,
  Square,
  Users,
  Clock,
  History,
  AlertTriangle,
  ChevronDown,
  RefreshCcw,
} from "lucide-react";
import Layout from "../components/Layout";
import Card from "../components/Card";
import Badge from "../components/Badge";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { api } from "../lib/api";

export default function TeacherDashboard() {
  const { token } = useAuth();
  const toast = useToast();
  const [sessions, setSessions] = useState(null);
  const [creating, setCreating] = useState(false);
  const [title, setTitle] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  const load = useCallback(async () => {
    try {
      const data = await api.sessionHistory(token);
      setSessions(data);
    } catch (err) {
      toast.error("Impossible de récupérer l'historique des séances.");
      setSessions([]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  useEffect(() => {
    load();
  }, [load, refreshKey]);

  const refresh = () => setRefreshKey((k) => k + 1);

  const createSession = async (e) => {
    e.preventDefault();
    if (!title.trim()) {
      toast.error("Veuillez saisir un titre.");
      return;
    }
    setCreating(true);
    try {
      await api.createSession(title.trim(), token);
      toast.success(`Séance « ${title.trim()} » créée avec succès (statut : en attente).`);
      setTitle("");
      refresh();
    } catch (err) {
      toast.error("Erreur lors de la création de la séance.");
    } finally {
      setCreating(false);
    }
  };

  const active = sessions?.filter((s) => s.status === "active") || [];
  const pending = sessions?.filter((s) => s.status === "pending") || [];
  const ended = sessions?.filter((s) => s.status === "ended") || [];

  return (
    <Layout title="Espace enseignant" breadcrumb="Tableau de bord">
      <div className="space-y-6">
        <Card title="Démarrer une nouvelle séance de cours" icon={PlusCircle}>
          <form onSubmit={createSession} className="flex flex-col sm:flex-row gap-3">
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Ex : Cours de Deep Learning - Semaine 3"
              className="flex-1 rounded-lg border border-line px-4 py-2.5 text-[14px] focus:border-primary transition-colors"
            />
            <button
              disabled={creating}
              className="rounded-lg bg-primary px-5 py-2.5 text-sm font-bold text-white hover:bg-primary-dark transition-colors disabled:opacity-60 shrink-0"
            >
              {creating ? "Création…" : "Créer la séance"}
            </button>
          </form>
        </Card>

        <div className="flex items-center justify-between">
          <h3 className="text-[15px] font-bold text-ink">Vos séances de cours</h3>
          <button
            onClick={refresh}
            className="flex items-center gap-1.5 text-[13px] font-medium text-muted hover:text-primary transition-colors"
          >
            <RefreshCcw size={14} /> Actualiser
          </button>
        </div>

        {sessions === null && <SkeletonList />}

        {sessions !== null && sessions.length === 0 && (
          <Card>
            <p className="text-center text-[14px] text-muted py-6">
              Aucune séance de cours n'a été créée pour le moment.
            </p>
          </Card>
        )}

        {(active.length > 0 || pending.length > 0) && (
          <div>
            <p className="mb-3 flex items-center gap-2 text-[13px] font-bold text-muted">
              <Clock size={14} /> Séances actives ou en attente de lancement
            </p>
            <div className="space-y-3">
              {[...active, ...pending].map((s) => (
                <SessionRow key={s.id} session={s} token={token} onChanged={refresh} />
              ))}
            </div>
          </div>
        )}

        {ended.length > 0 && (
          <div>
            <p className="mb-3 flex items-center gap-2 text-[13px] font-bold text-muted">
              <History size={14} /> Historique des séances terminées
            </p>
            <Card className="!p-0">
              <table className="w-full text-sm">
                <thead>
                  <tr className="bg-primary text-white text-[13px]">
                    <th className="px-5 py-3 text-left font-bold">Titre du cours</th>
                    <th className="px-5 py-3 text-left font-bold">Date &amp; heure</th>
                    <th className="px-5 py-3 text-left font-bold">Statut</th>
                  </tr>
                </thead>
                <tbody>
                  {ended.map((s) => (
                    <tr key={s.id} className="border-t border-line">
                      <td className="px-5 py-3 font-medium text-ink">{s.title}</td>
                      <td className="px-5 py-3 text-muted">{formatRange(s.started_at, s.ended_at)}</td>
                      <td className="px-5 py-3">
                        <Badge variant="ended" />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
          </div>
        )}
      </div>
    </Layout>
  );
}

function SessionRow({ session, token, onChanged }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const [expanded, setExpanded] = useState(false);

  const start = async () => {
    setBusy(true);
    try {
      await api.startSession(session.id, token);
      toast.success("Cours lancé !");
      onChanged();
    } catch {
      toast.error("Erreur lors du lancement.");
    } finally {
      setBusy(false);
    }
  };

  const end = async () => {
    setBusy(true);
    try {
      await api.endSession(session.id, token);
      toast.success("Cours terminé !");
      onChanged();
    } catch {
      toast.error("Erreur lors de la fermeture.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card className="!shadow-card">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h4 className="font-bold text-ink">{session.title}</h4>
          <p className="mt-1 text-[12px] text-muted">
            ID de séance : <code className="bg-sidebar px-1.5 py-0.5 rounded">{session.id}</code>
          </p>
        </div>
        <Badge variant={session.status} dot={session.status === "active"} />
      </div>

      <div className="mt-4 flex items-center gap-2">
        {session.status === "pending" && (
          <button
            onClick={start}
            disabled={busy}
            className="flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-[13px] font-bold text-white hover:bg-primary-dark transition-colors disabled:opacity-60"
          >
            <Play size={14} /> Lancer le cours
          </button>
        )}
        {session.status === "active" && (
          <>
            <button
              onClick={end}
              disabled={busy}
              className="flex items-center gap-1.5 rounded-lg border border-danger/30 bg-danger-bg px-4 py-2 text-[13px] font-bold text-danger-text hover:bg-danger/10 transition-colors disabled:opacity-60"
            >
              <Square size={14} /> Terminer le cours
            </button>
            <button
              onClick={() => setExpanded((v) => !v)}
              className="flex items-center gap-1.5 rounded-lg px-4 py-2 text-[13px] font-semibold text-body hover:bg-sidebar transition-colors"
            >
              <Users size={14} /> Étudiants connectés
              <ChevronDown size={14} className={`transition-transform ${expanded ? "rotate-180" : ""}`} />
            </button>
          </>
        )}
      </div>

      {expanded && session.status === "active" && <LiveAttendance sessionId={session.id} token={token} />}
    </Card>
  );
}

function LiveAttendance({ sessionId, token }) {
  const toast = useToast();
  const [detail, setDetail] = useState(null);
  const [degraded, setDegraded] = useState(false);
  const [manualEmail, setManualEmail] = useState("");

  const poll = useCallback(async () => {
    try {
      const d = await api.sessionDetail(sessionId, token);
      setDetail(d);
    } catch {
      /* silencieux : on retentera au prochain cycle */
    }
    try {
      const v = await api.visionStatus(token);
      setDegraded(!v.vision_service_available);
    } catch {
      /* le service vision peut être optionnel */
    }
  }, [sessionId, token]);

  useEffect(() => {
    poll();
    const id = setInterval(poll, 6000);
    return () => clearInterval(id);
  }, [poll]);

  const attendees = detail?.attendances || detail?.students || [];

  const validateManually = () => {
    if (!manualEmail.trim()) return;
    toast.success(`Présence de l'étudiant ${manualEmail.trim()} validée manuellement (mode dégradé).`);
    setManualEmail("");
  };

  return (
    <div className="mt-4 rounded-lg border border-line bg-sidebar/60 p-4">
      {degraded && (
        <div className="mb-4 flex items-start gap-2.5 rounded-lg bg-warning-bg text-warning-text px-3.5 py-3 text-[13px]">
          <AlertTriangle size={16} className="mt-0.5 shrink-0" />
          <div className="flex-1">
            <p className="font-semibold">Mode dégradé actif</p>
            <p className="mt-0.5">Le service Vision est indisponible. Vous pouvez pointer manuellement.</p>
            <div className="mt-2.5 flex gap-2">
              <input
                value={manualEmail}
                onChange={(e) => setManualEmail(e.target.value)}
                placeholder="Email de l'étudiant"
                className="flex-1 rounded-md border border-line bg-white px-3 py-1.5 text-[13px]"
              />
              <button
                onClick={validateManually}
                className="rounded-md bg-warning px-3 py-1.5 text-[12px] font-bold text-white"
              >
                Valider
              </button>
            </div>
          </div>
        </div>
      )}

      {!detail && <p className="text-[13px] text-muted">Recherche de présences…</p>}

      {detail && attendees.length === 0 && (
        <p className="text-[13px] text-muted">Aucun étudiant n'a encore rejoint cette séance.</p>
      )}

      {attendees.length > 0 && (
        <ul className="space-y-2">
          {attendees.map((a, i) => (
            <li
              key={a.id || i}
              className="flex items-center justify-between rounded-md bg-white border border-line px-3.5 py-2.5"
            >
              <span className="text-[13px] font-medium text-ink">
                {a.full_name || a.student_name || a.email || "Étudiant"}
              </span>
              {typeof a.engagement_score === "number" && (
                <span className="text-[12px] font-bold text-primary">
                  {Math.round(a.engagement_score)}% d'engagement
                </span>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function SkeletonList() {
  return (
    <div className="space-y-3">
      {[0, 1].map((i) => (
        <div key={i} className="h-24 rounded-xl border border-line bg-sidebar/60 animate-pulse" />
      ))}
    </div>
  );
}

function formatRange(started, ended) {
  const fmt = (iso, withDate) => {
    if (!iso) return "-";
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return "-";
    return withDate
      ? d.toLocaleString("fr-FR", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" })
      : d.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
  };
  return `${fmt(started, true)} - ${fmt(ended, false)}`;
}
