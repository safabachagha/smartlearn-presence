import { useEffect, useState, useCallback, useRef } from "react";
import { Link } from "react-router-dom";
import {
  Rocket, ScanFace, ShieldCheck, Lock, Trash2,
  AlertTriangle, Fingerprint, CheckCircle2, Eye, Brain,
  Activity, Smile, AlertOctagon, TrendingUp, Wifi, WifiOff,
} from "lucide-react";
import Layout from "../components/Layout";
import Card from "../components/Card";
import ScanCapture from "../components/ScanCapture";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { api } from "../lib/api";

export default function StudentSpace() {
  const [tab, setTab] = useState("join");
  const { user, token } = useAuth();
  const [hasNewActiveCourse, setHasNewActiveCourse] = useState(false);

  useEffect(() => {
    if (!user?.consent_given) return;
    let isMounted = true;
    const checkActive = async () => {
      try {
        const [activeData, attendanceData] = await Promise.all([
          api.activeSessions(token),
          api.myAttendance(token).catch(() => []),
        ]);
        if (!isMounted) return;
        const validatedIds = Array.isArray(attendanceData)
          ? attendanceData.map((att) => String(att.session_id))
          : [];
        const hasUnjoined =
          Array.isArray(activeData) &&
          activeData.some((s) => !validatedIds.includes(String(s.id)));
        setHasNewActiveCourse(hasUnjoined);
      } catch { /* silencieux */ }
    };
    checkActive();
    const interval = setInterval(checkActive, 2500);
    return () => { isMounted = false; clearInterval(interval); };
  }, [user?.consent_given, token]);

  return (
    <Layout title="Espace étudiant" breadcrumb="Rejoindre un cours &amp; RGPD">
      <div className="flex rounded-lg border border-line p-1 mb-6 bg-sidebar w-full sm:w-fit overflow-x-auto">
        {[["join", "Rejoindre un cours", Rocket], ["rgpd", "Empreinte faciale & RGPD", Lock]].map(
          ([key, label, Icon]) => (
            <button
              key={key}
              onClick={() => { setTab(key); if (key === "join") setHasNewActiveCourse(false); }}
              className={`relative flex items-center gap-2 rounded-md px-4 py-2 text-[13px] font-bold transition-colors ${
                tab === key ? "bg-white shadow-card text-primary" : "text-muted"
              }`}
            >
              <Icon size={15} /> {label}
              {key === "join" && hasNewActiveCourse && (
                <span className="relative flex h-2.5 w-2.5 ml-1">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75" />
                  <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-red-600" />
                </span>
              )}
            </button>
          )
        )}
      </div>
      {tab === "join" ? <JoinCourseTab consentGiven={user?.consent_given} /> : <RgpdTab />}
    </Layout>
  );
}

function JoinCourseTab({ consentGiven }) {
  const { token } = useAuth();
  const toast = useToast();
  const [sessions, setSessions] = useState(null);
  const [selected, setSelected] = useState("");
  const [file, setFile] = useState(null);
  const [status, setStatus] = useState("idle");
  const [message, setMessage] = useState("");
  const [validatedSessionIds, setValidatedSessionIds] = useState([]);

  const fetchActiveSessions = useCallback(async () => {
    if (!consentGiven) return;
    try {
      const [activeData, attendanceData] = await Promise.all([
        api.activeSessions(token),
        api.myAttendance(token).catch(() => []),
      ]);
      setSessions(activeData);
      if (activeData?.length && !selected) setSelected(activeData[0].id);
      if (Array.isArray(attendanceData)) {
        setValidatedSessionIds(attendanceData.map((att) => String(att.session_id)));
      }
    } catch {
      if (sessions === null) { toast.error("Erreur de récupération des cours actifs."); setSessions([]); }
    }
  }, [consentGiven, token, selected, sessions, toast]);

  useEffect(() => {
    fetchActiveSessions();
    const interval = setInterval(fetchActiveSessions, 2500);
    return () => clearInterval(interval);
  }, [fetchActiveSessions]);

  const prevSelectedRef = useRef(selected);
  useEffect(() => {
    if (selected !== prevSelectedRef.current) {
      prevSelectedRef.current = selected;
      if (selected && !validatedSessionIds.includes(String(selected))) {
        setFile(null); setStatus("idle"); setMessage("");
      }
    }
  }, [selected, validatedSessionIds]);

  const confirmJoin = async () => {
    if (!file || !selected) return;
    setStatus("scanning");
    setMessage("Analyse faciale et validation en cours…");
    try {
      const res = await api.joinSession(selected, file, token);
      setStatus("success");
      setMessage(res.message || "Présence validée avec succès !");
      setValidatedSessionIds((prev) => [...prev, String(selected)]);
      toast.success(res.message || "Présence validée avec succès !");
    } catch (err) {
      setStatus("error");
      setMessage(err.message || "Échec de la validation faciale.");
      toast.error(err.message || "Échec de la validation faciale.");
    }
  };

  if (!consentGiven) {
    return (
      <Card>
        <div className="flex items-start gap-3 text-warning-text bg-warning-bg rounded-lg px-4 py-3.5">
          <AlertTriangle size={18} className="mt-0.5 shrink-0" />
          <p className="text-[14px]">
            Vous devez accorder votre consentement RGPD pour utiliser la reconnaissance faciale
            (onglet « Empreinte faciale &amp; RGPD »).
          </p>
        </div>
      </Card>
    );
  }

  const alreadyValidated = Boolean(selected) && validatedSessionIds.includes(String(selected));

  return (
    <div className="grid lg:grid-cols-[1.1fr_1fr] gap-6">
      <Card title="Cours actifs actuellement" icon={ScanFace}>
        {sessions === null && <div className="h-10 rounded-lg bg-sidebar animate-pulse" />}
        {sessions?.length === 0 && (
          <p className="text-[14px] text-muted py-3">
            Aucun cours n'est actif pour le moment. Veuillez patienter que votre enseignant lance la séance.
          </p>
        )}
        {sessions?.length > 0 && (
          <>
            <label className="block text-[13px] font-semibold text-ink mb-2">
              Choisissez le cours à rejoindre
            </label>
            <select
              value={selected}
              onChange={(e) => setSelected(e.target.value)}
              className="w-full rounded-lg border border-line px-4 py-2.5 text-[14px] focus:border-primary transition-colors"
            >
              {sessions.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.course_title ? `${s.course_title} — ${s.title}` : s.title} {s.teacher_name ? `(Prof. ${s.teacher_name})` : ""}
                </option>
              ))}
            </select>
            {alreadyValidated ? (
              <div className="mt-6 flex items-center gap-3 rounded-lg bg-success-bg border border-success-text/20 px-4 py-4">
                <CheckCircle2 size={22} className="text-success-text shrink-0" />
                <div>
                  <p className="text-[14px] font-bold text-success-text">Présence validée !</p>
                  <p className="text-[13px] text-muted mt-0.5">
                    Votre présence à ce cours a bien été enregistrée. La séance est toujours en cours.
                  </p>
                </div>
              </div>
            ) : (
              <div className="mt-6 rounded-lg bg-sidebar/60 border border-line px-4 py-3.5 text-[13px] text-muted">
                Prenez une photo de votre visage (webcam ou fichier) pour enregistrer votre présence.
              </div>
            )}
          </>
        )}
      </Card>

      {sessions?.length > 0 && !alreadyValidated && (
        <Card title="Validation de votre identité" icon={Fingerprint}>
          <ScanCapture
            status={status} statusMessage={message}
            onCapture={(f) => { setFile(f); setStatus("ready"); setMessage(""); }}
            onReset={() => { setFile(null); setStatus("idle"); setMessage(""); }}
            onConfirm={confirmJoin} confirmText="✓ Valider ma présence"
          />
        </Card>
      )}

      {sessions?.length > 0 && alreadyValidated && (
        <Card title="Présence enregistrée" icon={CheckCircle2}>
          <div className="flex flex-col items-center justify-center p-6 text-center gap-4">
            <div className="w-16 h-16 rounded-full bg-emerald-100 flex items-center justify-center text-emerald-600">
              <CheckCircle2 size={36} />
            </div>
            <div>
              <h4 className="text-base font-bold text-ink">Présence validée avec succès !</h4>
              <p className="text-xs text-muted mt-1.5 max-w-sm">
                Votre présence au cours a bien été enregistrée par reconnaissance faciale.
              </p>
              <p className="text-xs text-muted mt-2 max-w-sm">
                Cliquez ci-dessous pour accéder directement à la page de séance avec la <b>webcam d'engagement en direct</b>, vos métriques temps réel, le résumé et le quiz.
              </p>
            </div>
            {/* Redirige vers la page de séance (webcam + KPIs + graphe live intégrés) */}
            <Link
              to={`/etudiant/seances/${selected}`}
              className="inline-flex items-center gap-2 rounded-xl bg-primary hover:bg-primary/90 px-5 py-2.5 text-xs font-bold text-white transition-all shadow-md mt-2"
            >
              <Activity size={16} /> Accéder à ma séance en direct →
            </Link>
          </div>
        </Card>
      )}
    </div>
  );
}

// ─── Onglet RGPD ─────────────────────────────────────────────────────────────
function RgpdTab() {
  const { user, token, refreshUser } = useAuth();
  const toast = useToast();
  const [savingConsent, setSavingConsent] = useState(false);
  const [enrollFile, setEnrollFile] = useState(null);
  const [enrollStatus, setEnrollStatus] = useState("idle");
  const [enrollMessage, setEnrollMessage] = useState("");
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    if (user?.has_face) setEnrollStatus("registered");
    else setEnrollStatus("idle");
  }, [user?.has_face]);

  const toggleConsent = async () => {
    setSavingConsent(true);
    try {
      await api.setConsent(!user.consent_given, token);
      await refreshUser();
      toast.success("Consentement mis à jour avec succès !");
    } catch { toast.error("Erreur de mise à jour du consentement."); }
    finally { setSavingConsent(false); }
  };

  const registerFace = async () => {
    if (!enrollFile) return;
    setEnrollStatus("scanning");
    setEnrollMessage("Génération et chiffrement biométrique en cours…");
    try {
      await api.registerFace(enrollFile, token);
      await refreshUser();
      setEnrollStatus("registered");
      setEnrollMessage("Votre empreinte faciale a été enregistrée et chiffrée avec succès !");
      toast.success("Empreinte faciale enregistrée avec succès !");
    } catch (err) {
      setEnrollStatus("error");
      setEnrollMessage(err.message || "Échec de l'enrôlement.");
      toast.error(err.message || "Échec de l'enrôlement.");
    }
  };

  const deleteFace = async () => {
    if (!window.confirm("Supprimer définitivement votre visage et vos données biométriques ?")) return;
    setDeleting(true);
    try {
      await api.deleteFace(token);
      await refreshUser();
      toast.success("Vos données ont été supprimées définitivement.");
      setEnrollFile(null); setEnrollStatus("idle"); setEnrollMessage("");
    } catch (err) { toast.error(err.message || "Échec de la suppression."); }
    finally { setDeleting(false); }
  };

  const faceAlreadyRegistered = enrollStatus === "registered";

  return (
    <div className="space-y-6 max-w-3xl">
      <Card title="Consentement RGPD" icon={ShieldCheck}>
        <div className="flex items-center justify-between mb-4">
          <span className="text-[13px] text-muted">Statut actuel</span>
          {user?.consent_given ? (
            <span className="rounded-full bg-success-bg text-success-text px-3 py-1 text-xs font-bold">Accordé</span>
          ) : (
            <span className="rounded-full bg-danger-bg text-danger-text px-3 py-1 text-xs font-bold">Non accordé</span>
          )}
        </div>
        <div className="border-l-4 border-primary bg-sidebar/60 rounded-r-lg px-4 py-3.5">
          <h4 className="text-[14px] font-bold text-primary mb-1.5">Politique de confidentialité des données biométriques</h4>
          <p className="text-[13px] text-muted leading-relaxed">
            En acceptant, vous autorisez SmartLearn Presence à générer une représentation vectorielle de votre visage
            (embedding) afin de valider automatiquement votre présence en cours.{" "}
            <b className="text-body">Sécurité :</b> vos données sont chiffrées avec AES-256-GCM.{" "}
            <b className="text-body">Droit à l'oubli :</b> vous pouvez retirer votre consentement à tout moment.
          </p>
        </div>
        <label className="mt-4 flex items-center gap-3 cursor-pointer select-none">
          <button
            type="button" onClick={toggleConsent} disabled={savingConsent}
            role="switch" aria-checked={Boolean(user?.consent_given)}
            className={`relative h-6 w-11 rounded-full transition-colors shrink-0 disabled:opacity-60 ${
              user?.consent_given ? "bg-primary" : "bg-line"
            }`}
          >
            <span className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-transform ${
              user?.consent_given ? "translate-x-5" : "translate-x-0.5"
            }`} />
          </button>
          <span className="text-[13px] text-body">
            J'accepte que mon visage soit analysé et converti en signature biométrique chiffrée.
          </span>
        </label>
      </Card>

      {user?.consent_given && (
        <>
          <Card title="Enrôlement de votre visage de référence" icon={Fingerprint}>
            {faceAlreadyRegistered ? (
              <div className="flex flex-col items-center gap-4 py-6 text-center">
                <div className="w-16 h-16 rounded-full bg-success-bg flex items-center justify-center">
                  <CheckCircle2 size={30} className="text-success-text" />
                </div>
                <div>
                  <p className="text-[15px] font-bold text-ink">Visage déjà enregistré</p>
                  <p className="text-[13px] text-muted mt-1.5 max-w-sm">
                    Votre empreinte faciale est active et chiffrée. Vous êtes prêt à valider votre présence.
                  </p>
                </div>
                {enrollMessage && (
                  <p className="text-[12px] text-success-text bg-success-bg rounded-lg px-3 py-2 w-full">{enrollMessage}</p>
                )}
              </div>
            ) : (
              <>
                <p className="text-[13px] text-muted mb-5">
                  Pour être reconnu lors des cours, enregistrez d'abord une photo claire de votre visage.
                </p>
                <ScanCapture
                  status={enrollStatus} statusMessage={enrollMessage}
                  onCapture={(f) => { setEnrollFile(f); setEnrollStatus("ready"); setEnrollMessage(""); }}
                  onReset={() => { setEnrollFile(null); setEnrollStatus("idle"); setEnrollMessage(""); }}
                  onConfirm={registerFace} confirmText="✓ Enregistrer mon visage"
                />
              </>
            )}
          </Card>

          <Card title="Droit à l'oubli (Article 17 du RGPD)" icon={Trash2}>
            <p className="text-[13px] text-muted mb-4">
              Vous pouvez effacer définitivement vos données biométriques et révoquer votre consentement.
            </p>
            <button
              onClick={deleteFace} disabled={deleting}
              className="flex items-center gap-2 rounded-lg border border-danger/30 bg-danger-bg px-4 py-2.5 text-[13px] font-bold text-danger-text hover:bg-danger/10 transition-colors disabled:opacity-60"
            >
              <Trash2 size={15} />
              {deleting ? "Suppression…" : "Supprimer définitivement mon visage et mes données"}
            </button>
          </Card>
        </>
      )}
    </div>
  );
}
