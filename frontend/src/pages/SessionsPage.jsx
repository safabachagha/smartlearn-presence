import { useCallback, useEffect, useState } from "react";
import {
  PlusCircle, Play, Square, Users, Clock, History, AlertTriangle,
  RefreshCcw, X, CheckCircle2, UserX, UserCheck, Calendar
} from "lucide-react";
import Layout from "../components/Layout";
import Card from "../components/Card";
import Badge from "../components/Badge";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { api, getBackendHost } from "../lib/api";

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

  const load = useCallback(async () => {
    try {
      const data = await api.sessionHistory(token);
      setSessions(data || []);
      // Sélectionner par défaut la séance active ou la plus récente
      if (data && data.length > 0 && !selectedSessionId) {
        const active = data.find((s) => s.status === "active");
        setSelectedSessionId(active ? active.id : data[0].id);
      }
    } catch {
      toast.error("Impossible de récupérer l'historique des séances.");
      setSessions([]);
    }
  }, [token, toast, selectedSessionId]);

  useEffect(() => {
    load();
  }, [load]);

  // Charger le détail de la séance sélectionnée (présents & absents)
  const loadDetail = useCallback(async () => {
    if (!selectedSessionId) {
      setSessionDetail(null);
      return;
    }
    try {
      const detail = await api.sessionDetail(selectedSessionId, token);
      setSessionDetail(detail);
    } catch {
      setSessionDetail(null);
    }
  }, [selectedSessionId, token]);

  useEffect(() => {
    loadDetail();
    const interval = setInterval(loadDetail, 5000);
    return () => clearInterval(interval);
  }, [loadDetail]);

  // Création de séance
  const createSession = async (e) => {
    e.preventDefault();
    if (!title.trim()) {
      toast.error("Veuillez saisir un titre de cours.");
      return;
    }
    setCreating(true);
    try {
      const res = await api.createSession(title.trim(), token);
      toast.success(`Séance « ${title.trim()} » créée avec succès.`);
      setTitle("");
      load();
      if (res?.id) setSelectedSessionId(res.id);
    } catch {
      toast.error("Erreur lors de la création de la séance.");
    } finally {
      setCreating(false);
    }
  };

  // Lancer le cours
  const startSession = async (id) => {
    try {
      await api.startSession(id, token);
      toast.success("Cours lancé en direct !");
      load();
    } catch {
      toast.error("Erreur lors du lancement.");
    }
  };

  // Terminer le cours
  const endSession = async (id) => {
    try {
      await api.endSession(id, token);
      toast.success("Cours terminé avec succès.");
      load();
    } catch {
      toast.error("Erreur lors de la fermeture.");
    }
  };

  // Pointage manuel
  const validateManually = async () => {
    if (!manualEmail.trim() || !selectedSessionId) return;
    setManualLoading(true);
    setManualSuccess("");
    try {
      await api.manualAttend(selectedSessionId, manualEmail.trim(), token);
      setManualSuccess(`Présence de ${manualEmail.trim()} validée avec succès.`);
      setManualEmail("");
      loadDetail();
    } catch (err) {
      toast.error(err.message || "Erreur lors du pointage manuel.");
    } finally {
      setManualLoading(false);
    }
  };

  const activeSessions = sessions?.filter((s) => s.status === "active") || [];
  const pendingSessions = sessions?.filter((s) => s.status === "pending") || [];
  const endedSessions = sessions?.filter((s) => s.status === "ended") || [];
  const currentSession = sessions?.find((s) => s.id === selectedSessionId);

  const attendees = sessionDetail?.attendances || [];
  const allStudents = sessionDetail?.students || [];

  return (
    <Layout title="Espace enseignant" breadcrumb="Gestion des séances">
      <div className="space-y-6">

        {/* ── 1. CRÉATION DE SÉANCE DE COURS ── */}
        <Card title="Créer une nouvelle séance de cours" icon={PlusCircle}>
          <form onSubmit={createSession} className="flex flex-col sm:flex-row gap-3">
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Ex : Cours de Français - Semaine 4 (Grammaire et Vocabulaire)"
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

        {/* ── 2. SÉANCES ACTIVES ET EN ATTENTE ── */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          
          {/* Séances Actives */}
          <Card title={`Séance en cours (${activeSessions.length})`} icon={Clock}>
            {activeSessions.length === 0 ? (
              <p className="text-xs text-slate-400 font-medium py-4 text-center">
                Aucun cours n'est actuellement en direct.
              </p>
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

          {/* Séances en attente de lancement */}
          <Card title={`Séances en attente de lancement (${pendingSessions.length})`} icon={Calendar}>
            {pendingSessions.length === 0 ? (
              <p className="text-xs text-slate-400 font-medium py-4 text-center">
                Aucune séance planifiée en attente.
              </p>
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

        {/* ── 3. LISTE DES ÉTUDIANTS PRÉSENTS ET ABSENTS + POINTAGE MANUEL ── */}
        {currentSession && (
          <Card
            title={`Liste d'émargement — ${currentSession.title}`}
            icon={Users}
          >
            {/* Barre de pointage manuel */}
            <div className="mb-5 bg-slate-50 p-4 rounded-xl border border-slate-200/80">
              <h5 className="text-xs font-extrabold text-slate-700 uppercase tracking-wider mb-2">Pointage Manuel de Présence</h5>
              <div className="flex flex-col sm:flex-row gap-2">
                <input
                  value={manualEmail}
                  onChange={(e) => setManualEmail(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && validateManually()}
                  placeholder="Saisissez l'email de l'étudiant à valider (ex: ahmed@esprit.tn)"
                  className="flex-1 rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs focus:border-indigo-500 outline-none"
                />
                <button
                  onClick={validateManually}
                  disabled={manualLoading || !manualEmail.trim()}
                  className="rounded-xl bg-indigo-600 hover:bg-indigo-700 px-4 py-2 text-xs font-bold text-white transition-all disabled:opacity-60 shrink-0"
                >
                  {manualLoading ? "Pointage…" : "Valider la présence"}
                </button>
              </div>
              {manualSuccess && (
                <p className="mt-2 text-xs font-semibold text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-1.5">
                  ✅ {manualSuccess}
                </p>
              )}
            </div>

            {/* Statistiques d'émargement */}
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mb-5">
              <div className="bg-emerald-50/60 border border-emerald-200 p-3 rounded-xl">
                <span className="text-[11px] font-bold text-emerald-700 uppercase">Présents</span>
                <p className="text-xl font-black text-emerald-800 mt-0.5">{attendees.length}</p>
              </div>
              <div className="bg-slate-100/80 border border-slate-200 p-3 rounded-xl">
                <span className="text-[11px] font-bold text-slate-600 uppercase">Total Inscrits</span>
                <p className="text-xl font-black text-slate-800 mt-0.5">{Math.max(attendees.length, allStudents.length || attendees.length)}</p>
              </div>
              <div className="bg-indigo-50/60 border border-indigo-200 p-3 rounded-xl col-span-2 sm:col-span-1">
                <span className="text-[11px] font-bold text-indigo-700 uppercase">Taux d'Émargement</span>
                <p className="text-xl font-black text-indigo-800 mt-0.5">
                  {Math.round((attendees.length / Math.max(1, allStudents.length || attendees.length)) * 100)}%
                </p>
              </div>
            </div>

            {/* Grille des étudiants */}
            {attendees.length === 0 ? (
              <p className="text-xs text-slate-400 font-medium py-6 text-center">
                Aucun étudiant n'a encore été enregistré pour cette séance.
              </p>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3 max-h-[450px] overflow-y-auto pr-1">
                {attendees.map((a, i) => {
                  const name = a.student?.full_name || a.full_name || a.student_name || a.student?.email || a.email || "Étudiant";
                  const photo = a.student?.photo_url ? `${getBackendHost()}${a.student.photo_url}` : null;

                  return (
                    <div
                      key={a.id || i}
                      className="flex items-center gap-3 bg-white p-3 rounded-xl border border-slate-200/80 shadow-sm"
                    >
                      {photo ? (
                        <button
                          onClick={() => setSelectedPhoto(photo)}
                          className="focus:outline-none shrink-0"
                          title="Agrandir la photo"
                        >
                          <img
                            src={photo}
                            alt={name}
                            className="w-10 h-10 rounded-full object-cover border-2 border-indigo-100 shadow-sm hover:scale-105 transition-transform"
                          />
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

        {/* ── 4. HISTORIQUE DES SÉANCES TERMINÉES ── */}
        <Card title={`Historique complet des séances terminées (${endedSessions.length})`} icon={History}>
          {endedSessions.length === 0 ? (
            <p className="text-xs text-slate-400 font-medium py-6 text-center">
              Aucune séance terminée enregistrée dans l'historique.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-slate-100 text-slate-600 font-bold border-b">
                    <th className="px-4 py-3 text-left">Titre du cours</th>
                    <th className="px-4 py-3 text-left">Date de début</th>
                    <th className="px-4 py-3 text-left">Date de fin</th>
                    <th className="px-4 py-3 text-left">Statut</th>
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
                      <td className="px-4 py-3 text-slate-500">{s.ended_at ? new Date(s.ended_at).toLocaleString("fr-FR") : "Terminé"}</td>
                      <td className="px-4 py-3"><Badge variant="ended" /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>

      </div>

      {/* Modal Zoom Photo Étudiant */}
      {selectedPhoto && (
        <div
          className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/70 backdrop-blur-sm p-4 animate-fadeIn"
          onClick={() => setSelectedPhoto(null)}
        >
          <div
            className="relative max-w-sm w-full bg-white p-3 rounded-2xl shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              onClick={() => setSelectedPhoto(null)}
              className="absolute -top-3 -right-3 w-8 h-8 flex items-center justify-center bg-white text-slate-700 rounded-full shadow-lg border border-slate-200 hover:text-indigo-600 transition-colors"
            >
              <X size={16} />
            </button>
            <img src={selectedPhoto} alt="Zoom Photo Étudiant" className="w-full h-auto rounded-xl object-cover shadow-sm" />
          </div>
        </div>
      )}
    </Layout>
  );
}
