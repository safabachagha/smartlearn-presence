import { useState, useEffect, useCallback } from "react";
import {
  FileQuestion, PlusCircle, CheckCircle2, XCircle, Clock, AlertCircle,
  Camera, Wifi, HelpCircle, ArrowRight, MessageSquare, ShieldCheck, Loader2,
  Building2, GraduationCap, UserCheck, Send, Filter
} from "lucide-react";
import Layout from "../components/Layout";
import Card from "../components/Card";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";

const CLAIM_TYPES = [
  { value: "camera_failure", label: "Panne caméra / Reconnaissance", icon: Camera },
  { value: "network_issue", label: "Problème réseau / Déconnexion", icon: Wifi },
  { value: "unjustified_absence", label: "Absence contestée / Justificatif", icon: AlertCircle },
  { value: "administrative", label: "Demande Administrative / Scolarité", icon: Building2 },
  { value: "technical", label: "Matériel / Problème Technique", icon: ShieldCheck },
  { value: "other", label: "Autre motif", icon: HelpCircle },
];

export default function ClaimsPage() {
  const { user, token } = useAuth();
  const role = user?.role || "student";

  const [claims, setClaims] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [teachersList, setTeachersList] = useState([]);
  const [studentsList, setStudentsList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filterStatus, setFilterStatus] = useState("all"); // all, pending, resolved

  // Formulaire d'émission
  const [showModal, setShowModal] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [formData, setFormData] = useState({
    recipient_role: role === "student" ? "teacher" : "admin",
    recipient_id: "",
    session_id: "",
    title: "",
    claim_type: "camera_failure",
    description: "",
  });
  const [formMsg, setFormMsg] = useState("");

  // Traitement / Résolution
  const [resolvingClaim, setResolvingClaim] = useState(null);
  const [teacherNote, setTeacherNote] = useState("");
  const [actionLoading, setActionLoading] = useState(false);

  const loadData = useCallback(async () => {
    try {
      setLoading(true);
      // Charger réclamations de cet utilisateur
      const claimsData = await api.getMyClaims(token).catch(() => []);
      setClaims(claimsData || []);

      // Chargement contextuel pour les formulaires
      if (role === "student") {
        const sessionsData = await api.studentSessions(token).catch(() => []);
        setSessions(sessionsData || []);
      } else if (role === "admin") {
        const [teachersRes, studentsRes] = await Promise.allSettled([
          api.getAdminUsers("teacher", "", token, 1, 100),
          api.getAdminUsers("student", "", token, 1, 100),
        ]);
        if (teachersRes.status === "fulfilled") setTeachersList(teachersRes.value?.items || []);
        if (studentsRes.status === "fulfilled") setStudentsList(studentsRes.value?.items || []);
      }
    } catch {
      /* silencieux */
    } finally {
      setLoading(false);
    }
  }, [token, role]);

  useEffect(() => {
    loadData();
    // Rafraîchissement automatique en tâche de fond toutes les 5 secondes
    const interval = setInterval(async () => {
      try {
        const claimsData = await api.getMyClaims(token).catch(() => []);
        setClaims(claimsData || []);
      } catch { /* silencieux */ }
    }, 5000);
    return () => clearInterval(interval);
  }, [loadData, token]);

  const handleSubmitClaim = async (e) => {
    e.preventDefault();
    if (!formData.description.trim()) {
      setFormMsg("Veuillez décrire le motif de votre réclamation.");
      return;
    }
    try {
      setSubmitting(true);
      setFormMsg("");
      await api.submitClaim(
        {
          recipient_role: formData.recipient_role,
          recipient_id: formData.recipient_id ? formData.recipient_id : null,
          session_id: formData.session_id ? formData.session_id : null,
          title: formData.title.trim() || null,
          claim_type: formData.claim_type,
          description: formData.description.trim(),
        },
        token
      );
      setShowModal(false);
      setFormData({
        recipient_role: role === "student" ? "teacher" : "admin",
        recipient_id: "",
        session_id: "",
        title: "",
        claim_type: "camera_failure",
        description: "",
      });
      // Recharger immédiatement
      const claimsData = await api.getMyClaims(token).catch(() => []);
      setClaims(claimsData || []);
    } catch (err) {
      setFormMsg(err.message || "Erreur lors de l'envoi de la réclamation.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleResolve = async (claimId, action) => {
    try {
      setActionLoading(true);
      await api.resolveClaim(claimId, { action, teacher_note: teacherNote.trim() || null }, token);
      setResolvingClaim(null);
      setTeacherNote("");
      // Recharger
      const claimsData = await api.getMyClaims(token).catch(() => []);
      setClaims(claimsData || []);
    } catch (err) {
      console.error(err);
    } finally {
      setActionLoading(false);
    }
  };

  const getSenderLabel = (c) => {
    const isSender = c.sender_id === user?.id || c.student_id === user?.id;
    if (isSender) return "Vous";
    const roleTag = c.sender_role === "admin" ? "Administration" : c.sender_role === "teacher" ? "Enseignant" : "Étudiant";
    if (c.sender_name) {
      return `${c.sender_name} (${roleTag})`;
    }
    return roleTag;
  };

  const getRecipientLabel = (c) => {
    const roleTag = c.recipient_role === "admin" ? "Administration" : c.recipient_role === "teacher" ? "Enseignant" : "Étudiant";
    if (c.recipient_name) {
      return `${c.recipient_name} (${roleTag})`;
    }
    if (c.recipient_role === "admin") return "Administration ESPRIT";
    if (c.recipient_role === "teacher") return "Enseignant";
    if (c.recipient_role === "student") return "Étudiant";
    return "Destinataire";
  };

  const filteredClaims = claims.filter((c) => {
    if (filterStatus === "pending") return c.status === "pending";
    if (filterStatus === "resolved") return c.status === "approved" || c.status === "rejected";
    return true;
  });

  return (
    <Layout>
      <div className="space-y-6 max-w-5xl mx-auto pb-12">
        {/* ─── En-tête ──────────────────────────────────────────────────────── */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2.5">
              <FileQuestion className="text-primary" size={28} />
              Gestion des Réclamations &amp; Requêtes
            </h1>
            <p className="text-sm text-slate-500 mt-1">
              Espace sécurisé d'échange entre Étudiants, Enseignants et Administration.
            </p>
          </div>

          <button
            onClick={() => {
              setFormMsg("");
              setShowModal(true);
            }}
            className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl font-bold text-xs bg-primary hover:bg-primary/90 text-white shadow-sm transition active:scale-95 shrink-0"
          >
            <PlusCircle size={16} />
            Déposer une réclamation
          </button>
        </div>

        {/* ─── Filtres d'affichage ─────────────────────────────────────────── */}
        <div className="flex items-center gap-2 border-b border-slate-200 dark:border-white/10 pb-3">
          <Filter size={15} className="text-slate-400" />
          <span className="text-xs font-semibold text-slate-500 mr-2">Filtrer :</span>
          <button
            onClick={() => setFilterStatus("all")}
            className={`px-3 py-1 text-xs font-bold rounded-lg transition ${
              filterStatus === "all"
                ? "bg-slate-900 dark:bg-white text-white dark:text-slate-900"
                : "text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-white/5"
            }`}
          >
            Toutes ({claims.length})
          </button>
          <button
            onClick={() => setFilterStatus("pending")}
            className={`px-3 py-1 text-xs font-bold rounded-lg transition ${
              filterStatus === "pending"
                ? "bg-amber-500 text-white"
                : "text-amber-700 dark:text-amber-300 hover:bg-amber-50 dark:hover:bg-amber-900/20"
            }`}
          >
            En attente ({claims.filter((c) => c.status === "pending").length})
          </button>
          <button
            onClick={() => setFilterStatus("resolved")}
            className={`px-3 py-1 text-xs font-bold rounded-lg transition ${
              filterStatus === "resolved"
                ? "bg-emerald-600 text-white"
                : "text-emerald-700 dark:text-emerald-300 hover:bg-emerald-50 dark:hover:bg-emerald-900/20"
            }`}
          >
            Traitées ({claims.filter((c) => c.status !== "pending").length})
          </button>
        </div>

        {/* ─── Modal Déposer une réclamation ───────────────────────────────── */}
        {showModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-fadeIn">
            <div className="bg-white dark:bg-slate-900 rounded-2xl p-6 w-full max-w-lg shadow-2xl border border-slate-200 dark:border-white/10 space-y-4 max-h-[90vh] overflow-y-auto">
              <div className="flex items-center justify-between border-b border-slate-100 dark:border-white/10 pb-3">
                <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                  <Send className="text-primary" size={18} />
                  Nouvelle réclamation / requête
                </h3>
                <button
                  onClick={() => setShowModal(false)}
                  className="text-slate-400 hover:text-slate-600 dark:hover:text-white"
                >
                  <XCircle size={20} />
                </button>
              </div>

              {formMsg && (
                <div className="p-3 rounded-xl bg-red-50 dark:bg-red-900/20 text-red-700 dark:text-red-300 text-xs font-medium flex items-center gap-2">
                  <AlertCircle size={15} className="shrink-0" />
                  {formMsg}
                </div>
              )}

              <form onSubmit={handleSubmitClaim} className="space-y-4">
                {/* 1. Choix du Destinataire */}
                <div>
                  <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1.5">
                    1. À qui adressez-vous cette réclamation ? *
                  </label>
                  <div className="grid grid-cols-2 gap-2">
                    {role === "student" && (
                      <>
                        <button
                          type="button"
                          onClick={() => setFormData({ ...formData, recipient_role: "teacher" })}
                          className={`p-3 rounded-xl border text-left flex items-center gap-2.5 transition ${
                            formData.recipient_role === "teacher"
                              ? "bg-primary/10 border-primary text-primary font-bold shadow-sm"
                              : "border-slate-200 dark:border-white/10 text-slate-600 dark:text-slate-400 hover:bg-slate-50"
                          }`}
                        >
                          <GraduationCap size={18} className="shrink-0" />
                          <div>
                            <p className="text-xs font-bold">Mon Enseignant</p>
                            <p className="text-[10px] text-slate-400">Séance, présence, caméra</p>
                          </div>
                        </button>

                        <button
                          type="button"
                          onClick={() => setFormData({ ...formData, recipient_role: "admin", session_id: "" })}
                          className={`p-3 rounded-xl border text-left flex items-center gap-2.5 transition ${
                            formData.recipient_role === "admin"
                              ? "bg-primary/10 border-primary text-primary font-bold shadow-sm"
                              : "border-slate-200 dark:border-white/10 text-slate-600 dark:text-slate-400 hover:bg-slate-50"
                          }`}
                        >
                          <Building2 size={18} className="shrink-0" />
                          <div>
                            <p className="text-xs font-bold">L'Administration</p>
                            <p className="text-[10px] text-slate-400">Scolarité, technique</p>
                          </div>
                        </button>
                      </>
                    )}

                    {role === "teacher" && (
                      <>
                        <button
                          type="button"
                          onClick={() => setFormData({ ...formData, recipient_role: "admin" })}
                          className={`p-3 rounded-xl border text-left flex items-center gap-2.5 transition ${
                            formData.recipient_role === "admin"
                              ? "bg-primary/10 border-primary text-primary font-bold shadow-sm"
                              : "border-slate-200 dark:border-white/10 text-slate-600 dark:text-slate-400 hover:bg-slate-50"
                          }`}
                        >
                          <Building2 size={18} className="shrink-0" />
                          <div>
                            <p className="text-xs font-bold">L'Administration</p>
                            <p className="text-[10px] text-slate-400">Salle, matériel, emploi du temps</p>
                          </div>
                        </button>

                        <button
                          type="button"
                          onClick={() => setFormData({ ...formData, recipient_role: "student" })}
                          className={`p-3 rounded-xl border text-left flex items-center gap-2.5 transition ${
                            formData.recipient_role === "student"
                              ? "bg-primary/10 border-primary text-primary font-bold shadow-sm"
                              : "border-slate-200 dark:border-white/10 text-slate-600 dark:text-slate-400 hover:bg-slate-50"
                          }`}
                        >
                          <UserCheck size={18} className="shrink-0" />
                          <div>
                            <p className="text-xs font-bold">Un Étudiant</p>
                            <p className="text-[10px] text-slate-400">Note ou avertissement formel</p>
                          </div>
                        </button>
                      </>
                    )}

                    {role === "admin" && (
                      <>
                        <button
                          type="button"
                          onClick={() => setFormData({ ...formData, recipient_role: "teacher" })}
                          className={`p-3 rounded-xl border text-left flex items-center gap-2.5 transition ${
                            formData.recipient_role === "teacher"
                              ? "bg-primary/10 border-primary text-primary font-bold shadow-sm"
                              : "border-slate-200 dark:border-white/10 text-slate-600 dark:text-slate-400 hover:bg-slate-50"
                          }`}
                        >
                          <GraduationCap size={18} className="shrink-0" />
                          <div>
                            <p className="text-xs font-bold">Enseignant</p>
                            <p className="text-[10px] text-slate-400">Message administratif</p>
                          </div>
                        </button>

                        <button
                          type="button"
                          onClick={() => setFormData({ ...formData, recipient_role: "student" })}
                          className={`p-3 rounded-xl border text-left flex items-center gap-2.5 transition ${
                            formData.recipient_role === "student"
                              ? "bg-primary/10 border-primary text-primary font-bold shadow-sm"
                              : "border-slate-200 dark:border-white/10 text-slate-600 dark:text-slate-400 hover:bg-slate-50"
                          }`}
                        >
                          <UserCheck size={18} className="shrink-0" />
                          <div>
                            <p className="text-xs font-bold">Étudiant</p>
                            <p className="text-[10px] text-slate-400">Convocation ou régularisation</p>
                          </div>
                        </button>
                      </>
                    )}
                  </div>
                </div>

                {/* Choix Enseignant spécifique (si Admin) */}
                {role === "admin" && formData.recipient_role === "teacher" && (
                  <div>
                    <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1.5">
                      Enseignant destinataire (optionnel)
                    </label>
                    <select
                      value={formData.recipient_id}
                      onChange={(e) => setFormData({ ...formData, recipient_id: e.target.value })}
                      className="w-full text-xs font-medium p-2.5 rounded-xl border border-slate-200 dark:border-white/10 bg-slate-50 dark:bg-white/5 text-slate-900 dark:text-white outline-none focus:ring-2 focus:ring-primary/20"
                    >
                      <option value="">Tous les enseignants (Général)</option>
                      {teachersList.map((t) => (
                        <option key={t.id} value={t.id}>
                          {t.full_name} ({t.email})
                        </option>
                      ))}
                    </select>
                  </div>
                )}

                {/* Choix Étudiant spécifique (si Admin) */}
                {role === "admin" && formData.recipient_role === "student" && (
                  <div>
                    <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1.5">
                      Étudiant destinataire (optionnel)
                    </label>
                    <select
                      value={formData.recipient_id}
                      onChange={(e) => setFormData({ ...formData, recipient_id: e.target.value })}
                      className="w-full text-xs font-medium p-2.5 rounded-xl border border-slate-200 dark:border-white/10 bg-slate-50 dark:bg-white/5 text-slate-900 dark:text-white outline-none focus:ring-2 focus:ring-primary/20"
                    >
                      <option value="">Tous les étudiants (Général)</option>
                      {studentsList.map((st) => (
                        <option key={st.id} value={st.id}>
                          {st.full_name} ({st.email})
                        </option>
                      ))}
                    </select>
                  </div>
                )}

                {/* 2. Séance concernée (si adressé à l'enseignant par un étudiant) */}
                {role === "student" && formData.recipient_role === "teacher" && (
                  <div>
                    <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1.5">
                      Séance de cours concernée (optionnel)
                    </label>
                    <select
                      value={formData.session_id}
                      onChange={(e) => setFormData({ ...formData, session_id: e.target.value })}
                      className="w-full text-xs font-medium p-2.5 rounded-xl border border-slate-200 dark:border-white/10 bg-slate-50 dark:bg-white/5 text-slate-900 dark:text-white outline-none focus:ring-2 focus:ring-primary/20"
                    >
                      <option value="">Séance générale / Non liée à une séance précise</option>
                      {sessions.map((s) => (
                        <option key={s.id} value={s.id}>
                          {s.title} ({new Date(s.started_at || s.created_at).toLocaleDateString("fr-FR")})
                        </option>
                      ))}
                    </select>
                  </div>
                )}

                {/* 3. Objet / Titre */}
                <div>
                  <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1.5">
                    Objet de la réclamation
                  </label>
                  <input
                    type="text"
                    value={formData.title}
                    onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                    placeholder="Ex: Absence contestée séance NLP, Problème caméra..."
                    className="w-full text-xs font-medium p-2.5 rounded-xl border border-slate-200 dark:border-white/10 bg-slate-50 dark:bg-white/5 text-slate-900 dark:text-white outline-none focus:ring-2 focus:ring-primary/20"
                  />
                </div>

                {/* 4. Type de motif */}
                <div>
                  <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1.5">
                    Catégorie du motif *
                  </label>
                  <div className="grid grid-cols-2 gap-2">
                    {CLAIM_TYPES.map((t) => {
                      const Icon = t.icon;
                      const active = formData.claim_type === t.value;
                      return (
                        <button
                          key={t.value}
                          type="button"
                          onClick={() => setFormData({ ...formData, claim_type: t.value })}
                          className={`p-2 rounded-xl border text-left flex items-center gap-2 transition ${
                            active
                              ? "bg-primary/10 border-primary text-primary font-bold text-xs"
                              : "border-slate-200 dark:border-white/10 hover:bg-slate-50 text-slate-600 dark:text-slate-400 text-xs"
                          }`}
                        >
                          <Icon size={14} className="shrink-0" />
                          <span className="truncate">{t.label}</span>
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* 5. Description */}
                <div>
                  <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1.5">
                    Description détaillée *
                  </label>
                  <textarea
                    rows={4}
                    value={formData.description}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    placeholder="Détaillez clairement votre situation ou votre demande..."
                    className="w-full text-xs font-medium p-3 rounded-xl border border-slate-200 dark:border-white/10 bg-slate-50 dark:bg-white/5 text-slate-900 dark:text-white outline-none focus:ring-2 focus:ring-primary/20 resize-none"
                    required
                  />
                </div>

                <div className="flex justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setShowModal(false)}
                    className="px-4 py-2 text-xs font-bold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100"
                  >
                    Annuler
                  </button>
                  <button
                    type="submit"
                    disabled={submitting}
                    className="px-4 py-2 text-xs font-bold rounded-xl bg-primary text-white hover:bg-primary/90 flex items-center gap-1.5 shadow-sm"
                  >
                    {submitting ? <Loader2 size={14} className="animate-spin" /> : <Send size={14} />}
                    Envoyer la réclamation
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* ─── Modal Traitement / Résolution (Destinataire / Prof / Admin) ─── */}
        {resolvingClaim && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-fadeIn">
            <div className="bg-white dark:bg-slate-900 rounded-2xl p-6 w-full max-w-md shadow-2xl border border-slate-200 dark:border-white/10 space-y-4">
              <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <ShieldCheck className="text-primary" size={20} />
                Décision sur la réclamation
              </h3>
              <p className="text-xs text-slate-500">
                Vous pouvez ajouter une note d'explication pour l'émetteur. En cas d'approbation, la réclamation sera validée et sa présence sera régularisée si elle est liée à une séance.
              </p>

              <textarea
                rows={3}
                value={teacherNote}
                onChange={(e) => setTeacherNote(e.target.value)}
                placeholder="Remarque ou décision explicative (optionnel)..."
                className="w-full text-xs font-medium p-3 rounded-xl border border-slate-200 dark:border-white/10 bg-slate-50 dark:bg-white/5 text-slate-900 dark:text-white outline-none focus:ring-2 focus:ring-primary/20 resize-none"
              />

              <div className="flex items-center justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setResolvingClaim(null)}
                  className="px-3.5 py-2 text-xs font-bold rounded-xl text-slate-600 hover:bg-slate-100"
                >
                  Annuler
                </button>
                <button
                  disabled={actionLoading}
                  onClick={() => handleResolve(resolvingClaim.id, "reject")}
                  className="px-3.5 py-2 text-xs font-bold rounded-xl bg-red-100 hover:bg-red-200 text-red-700 flex items-center gap-1.5"
                >
                  <XCircle size={14} />
                  Rejeter
                </button>
                <button
                  disabled={actionLoading}
                  onClick={() => handleResolve(resolvingClaim.id, "approve")}
                  className="px-4 py-2 text-xs font-bold rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white flex items-center gap-1.5 shadow-sm"
                >
                  {actionLoading ? <Loader2 size={14} className="animate-spin" /> : <CheckCircle2 size={14} />}
                  Approuver la réclamation
                </button>
              </div>
            </div>
          </div>
        )}

        {/* ─── Liste des Réclamations ───────────────────────────────────────── */}
        {loading ? (
          <div className="py-20 text-center text-slate-400">
            <Loader2 className="animate-spin mx-auto mb-2 text-primary" size={32} />
            <p className="text-xs">Chargement de votre historique sécurisé...</p>
          </div>
        ) : filteredClaims.length === 0 ? (
          <Card>
            <div className="py-16 text-center text-slate-400">
              <FileQuestion className="mx-auto mb-3 opacity-30 text-primary" size={48} />
              <p className="text-sm font-semibold text-slate-600 dark:text-slate-300">
                Aucune réclamation dans cette catégorie.
              </p>
              <p className="text-xs text-slate-400 mt-1 max-w-sm mx-auto">
                Vos échanges et réclamations envoyées ou reçues s'afficheront ici en toute sécurité.
              </p>
            </div>
          </Card>
        ) : (
          <div className="space-y-4">
            {filteredClaims.map((c) => {
              const typeObj = CLAIM_TYPES.find((t) => t.value === c.claim_type) || CLAIM_TYPES[5];
              const Icon = typeObj.icon;
              const isSender = c.sender_id === user?.id || c.student_id === user?.id;

              return (
                <Card key={c.id} className="space-y-3.5 hover:border-primary/40 transition">
                  <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3 border-b border-slate-100 dark:border-white/5 pb-3">
                    <div className="flex items-start gap-3">
                      <div className="w-10 h-10 rounded-xl bg-primary/10 text-primary flex items-center justify-center shrink-0 mt-0.5">
                        <Icon size={20} />
                      </div>
                      <div>
                        <div className="flex items-center gap-2 flex-wrap">
                          <h4 className="text-sm font-bold text-slate-900 dark:text-white">
                            {c.title || typeObj.label}
                          </h4>
                          <span className="text-[11px] px-2 py-0.5 rounded-full bg-slate-100 dark:bg-white/10 text-slate-600 dark:text-slate-300 font-semibold">
                            {typeObj.label}
                          </span>
                        </div>

                        {/* Trajet Expéditeur ➔ Destinataire */}
                        <p className="text-xs text-slate-500 mt-1 flex items-center gap-1.5 flex-wrap">
                          <span className="font-semibold text-slate-700 dark:text-slate-300">
                            {getSenderLabel(c)}
                          </span>
                          <ArrowRight size={12} className="text-slate-400" />
                          <span className="font-semibold text-primary">
                            {getRecipientLabel(c)}
                          </span>
                          {c.session_title && (
                            <>
                              <span className="text-slate-300">•</span>
                              <span className="text-slate-500 italic">Séance : {c.session_title}</span>
                            </>
                          )}
                          <span className="text-slate-300">•</span>
                          <span className="text-[11px]">
                            {new Date(c.created_at).toLocaleString("fr-FR", {
                              day: "numeric",
                              month: "short",
                              hour: "2-digit",
                              minute: "2-digit",
                            })}
                          </span>
                        </p>
                      </div>
                    </div>

                    {/* Statut Badge */}
                    <div className="shrink-0">
                      {c.status === "pending" && (
                        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-amber-50 dark:bg-amber-900/20 text-amber-700 dark:text-amber-300 border border-amber-200 dark:border-amber-800">
                          <Clock size={12} className="animate-pulse" />
                          En attente
                        </span>
                      )}
                      {c.status === "approved" && (
                        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-emerald-50 dark:bg-emerald-900/20 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800">
                          <CheckCircle2 size={12} />
                          Approuvée (Validée)
                        </span>
                      )}
                      {c.status === "rejected" && (
                        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-red-50 dark:bg-red-900/20 text-red-700 dark:text-red-300 border border-red-200 dark:border-red-800">
                          <XCircle size={12} />
                          Rejetée
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Description */}
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-white/5 border border-slate-100 dark:border-white/5 text-xs text-slate-700 dark:text-slate-300">
                    <p className="font-semibold text-[11px] text-slate-400 dark:text-slate-500 mb-1 flex items-center gap-1">
                      <MessageSquare size={12} /> Explication :
                    </p>
                    <p className="leading-relaxed">{c.description}</p>
                  </div>

                  {/* Note de réponse si résolue */}
                  {c.teacher_note && (
                    <div className="p-3 rounded-xl bg-blue-50/60 dark:bg-blue-900/10 border border-blue-100 dark:border-blue-800/30 text-xs text-blue-900 dark:text-blue-200">
                      <p className="font-bold text-[11px] mb-0.5">Décision / Remarque du destinataire :</p>
                      <p>{c.teacher_note}</p>
                    </div>
                  )}

                  {/* Bouton de traitement pour le destinataire */}
                  {!isSender && c.status === "pending" && (
                    <div className="flex items-center justify-end gap-2 pt-2 border-t border-slate-100 dark:border-white/5">
                      <button
                        onClick={() => {
                          setResolvingClaim(c);
                          setTeacherNote("");
                        }}
                        className="px-4 py-2 text-xs font-bold rounded-xl bg-slate-900 dark:bg-white text-white dark:text-slate-900 hover:opacity-90 transition flex items-center gap-1.5 shadow-sm"
                      >
                        <ShieldCheck size={14} />
                        Traiter la réclamation
                      </button>
                    </div>
                  )}
                </Card>
              );
            })}
          </div>
        )}
      </div>
    </Layout>
  );
}
