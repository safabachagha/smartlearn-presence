import { useEffect, useState, useCallback, useRef } from "react";
import {
  Rocket,
  ScanFace,
  ShieldCheck,
  Lock,
  Trash2,
  AlertTriangle,
  Fingerprint,
  CheckCircle2,
} from "lucide-react";
import Layout from "../components/Layout";
import Card from "../components/Card";
import ScanCapture from "../components/ScanCapture";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { api } from "../lib/api";

/**
 * Page principale de l'espace étudiant.
 * Contient deux onglets :
 * - "Rejoindre un cours" : validation de la présence via reconnaissance faciale
 * - "Empreinte faciale & RGPD" : gestion du consentement et de l'enrôlement biométrique
 */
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
        const validatedIds = Array.isArray(attendanceData) ? attendanceData.map((att) => String(att.session_id)) : [];
        const hasUnjoined = Array.isArray(activeData) && activeData.some((s) => !validatedIds.includes(String(s.id)));
        setHasNewActiveCourse(hasUnjoined);
      } catch {
        /* silencieux */
      }
    };
    checkActive();
    const interval = setInterval(checkActive, 5000);
    return () => {
      isMounted = false;
      clearInterval(interval);
    };
  }, [user?.consent_given, token]);

  return (
    <Layout title="Espace étudiant" breadcrumb="Rejoindre un cours &amp; RGPD">
      <div className="flex rounded-lg border border-line p-1 mb-6 bg-sidebar w-fit">
        {[
          ["join", "Rejoindre un cours", Rocket],
          ["rgpd", "Empreinte faciale & RGPD", Lock],
        ].map(([key, label, Icon]) => (
          <button
            key={key}
            onClick={() => {
              setTab(key);
              if (key === "join") setHasNewActiveCourse(false);
            }}
            className={`relative flex items-center gap-2 rounded-md px-4 py-2 text-[13px] font-bold transition-colors ${
              tab === key ? "bg-white shadow-card text-primary" : "text-muted"
            }`}
          >
            <Icon size={15} /> {label}
            {key === "join" && hasNewActiveCourse && (
              <span className="relative flex h-2.5 w-2.5 ml-1">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-red-600"></span>
              </span>
            )}
          </button>
        ))}
      </div>

      {tab === "join" ? <JoinCourseTab consentGiven={user?.consent_given} /> : <RgpdTab />}
    </Layout>
  );
}

/**
 * Onglet "Rejoindre un cours".
 * Affiche les séances actives et permet à l'étudiant de valider sa présence.
 * Une fois la présence validée pour une séance, la webcam est désactivée
 * et un message de confirmation s'affiche à la place.
 */
function JoinCourseTab({ consentGiven }) {
  const { token } = useAuth();
  const toast = useToast();
  const [sessions, setSessions] = useState(null);
  const [selected, setSelected] = useState("");
  const [file, setFile] = useState(null);
  const [status, setStatus] = useState("idle");
  const [message, setMessage] = useState("");
  // Mémorise les IDs de sessions dont la présence a été validée (récupérés en BDD)
  const [validatedSessionIds, setValidatedSessionIds] = useState([]);

  const fetchActiveSessions = useCallback(async () => {
    if (!consentGiven) return;
    try {
      const [activeData, attendanceData] = await Promise.all([
        api.activeSessions(token),
        api.myAttendance(token).catch(() => []),
      ]);
      setSessions(activeData);
      if (activeData?.length && !selected) {
        setSelected(activeData[0].id);
      }
      if (Array.isArray(attendanceData)) {
        const ids = attendanceData.map((att) => String(att.session_id));
        setValidatedSessionIds(ids);
      }
    } catch {
      if (sessions === null) {
        toast.error("Erreur de récupération des cours actifs.");
        setSessions([]);
      }
    }
  }, [consentGiven, token, selected, sessions, toast]);

  useEffect(() => {
    fetchActiveSessions();
    const interval = setInterval(fetchActiveSessions, 5000);
    return () => clearInterval(interval);
  }, [fetchActiveSessions]);

  // Réinitialise la webcam UNIQUEMENT si l'étudiant choisit un autre cours
  const prevSelectedRef = useRef(selected);
  useEffect(() => {
    if (selected !== prevSelectedRef.current) {
      prevSelectedRef.current = selected;
      if (selected && !validatedSessionIds.includes(String(selected))) {
        setFile(null);
        setStatus("idle");
        setMessage("");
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
      // Ajouter cet ID pour bloquer définitivement la re-validation sur cette séance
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

  // True si la présence de l'étudiant est déjà enregistrée en BDD pour ce cours
  const alreadyValidated = Boolean(selected) && validatedSessionIds.includes(String(selected));

  return (
    <div className="grid lg:grid-cols-[1.1fr_1fr] gap-6">
      {/* ── Panneau gauche : sélection du cours ── */}
      <Card title="Cours actifs actuellement" icon={ScanFace}>
        {sessions === null && (
          <div className="h-10 rounded-lg bg-sidebar animate-pulse" />
        )}
        {sessions?.length === 0 && (
          <p className="text-[14px] text-muted py-3">
            Aucun cours n'est actif pour le moment. Veuillez patienter que votre enseignant lance
            la séance.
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
                  {s.title}
                </option>
              ))}
            </select>

            {alreadyValidated ? (
              /* Présence déjà validée : message de confirmation */
              <div className="mt-6 flex items-center gap-3 rounded-lg bg-success-bg border border-success-text/20 px-4 py-4">
                <CheckCircle2 size={22} className="text-success-text shrink-0" />
                <div>
                  <p className="text-[14px] font-bold text-success-text">Présence validée !</p>
                  <p className="text-[13px] text-muted mt-0.5">
                    Votre présence à ce cours a bien été enregistrée. La séance est toujours en
                    cours, vous n'avez rien d'autre à faire.
                  </p>
                </div>
              </div>
            ) : (
              /* Inviter l'étudiant à scanner son visage */
              <div className="mt-6 rounded-lg bg-sidebar/60 border border-line px-4 py-3.5 text-[13px] text-muted">
                Prenez une photo de votre visage (webcam ou fichier) pour enregistrer votre
                présence à ce cours.
              </div>
            )}
          </>
        )}
      </Card>

      {/* ── Panneau droit : validation d'identité ── */}
      {sessions?.length > 0 && !alreadyValidated && (
        <Card title="Validation de votre identité" icon={Fingerprint}>
          <ScanCapture
            status={status}
            statusMessage={message}
            onCapture={(f) => {
              setFile(f);
              setStatus("ready");
              setMessage("");
            }}
            onReset={() => {
              setFile(null);
              setStatus("idle");
              setMessage("");
            }}
            onConfirm={confirmJoin}
            confirmText="✓ Valider ma présence"
          />
        </Card>
      )}

      {sessions?.length > 0 && alreadyValidated && (
        /* Panneau de confirmation affiché après validation réussie */
        <Card title="Validation de votre identité" icon={Fingerprint}>
          <div className="flex flex-col items-center justify-center gap-4 py-8 text-center">
            <div className="w-16 h-16 rounded-full bg-success-bg flex items-center justify-center">
              <CheckCircle2 size={32} className="text-success-text" />
            </div>
            <div>
              <p className="text-[15px] font-bold text-ink">Identité confirmée</p>
              <p className="text-[13px] text-muted mt-1.5 max-w-xs">
                Votre visage a été reconnu et votre présence est enregistrée. La webcam a été
                désactivée car il n'est plus nécessaire de re-scanner votre visage pour cette séance.
              </p>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}

/**
 * Onglet "Empreinte faciale & RGPD".
 * - Gère le consentement RGPD de l'étudiant.
 * - Si aucune empreinte n'est enregistrée, affiche la webcam pour l'enrôlement.
 * - Si une empreinte existe déjà (has_face = true), bloque la webcam et
 *   affiche un message de confirmation pour éviter les doublons.
 * - Permet la suppression définitive des données biométriques (droit à l'oubli RGPD).
 */
function RgpdTab() {
  const { user, token, refreshUser } = useAuth();
  const toast = useToast();
  const [savingConsent, setSavingConsent] = useState(false);
  const [enrollFile, setEnrollFile] = useState(null);
  const [enrollStatus, setEnrollStatus] = useState("idle");
  const [enrollMessage, setEnrollMessage] = useState("");
  const [deleting, setDeleting] = useState(false);

  // Dès le chargement, si le backend indique que l'empreinte existe,
  // on place le statut à "registered" pour bloquer la webcam immédiatement.
  useEffect(() => {
    if (user?.has_face) {
      setEnrollStatus("registered");
    } else {
      setEnrollStatus("idle");
    }
  }, [user?.has_face]);

  /** Active ou révoque le consentement RGPD de l'étudiant. */
  const toggleConsent = async () => {
    setSavingConsent(true);
    try {
      await api.setConsent(!user.consent_given, token);
      await refreshUser();
      toast.success("Consentement mis à jour avec succès !");
    } catch {
      toast.error("Erreur de mise à jour du consentement.");
    } finally {
      setSavingConsent(false);
    }
  };

  /** Envoie la photo au backend pour extraire et chiffrer l'empreinte faciale. */
  const registerFace = async () => {
    if (!enrollFile) return;
    setEnrollStatus("scanning");
    setEnrollMessage("Génération et chiffrement biométrique en cours…");
    try {
      await api.registerFace(enrollFile, token);
      await refreshUser();
      setEnrollStatus("registered");
      setEnrollMessage("Votre empreinte faciale de référence a été enregistrée et chiffrée avec succès !");
      toast.success("Empreinte faciale enregistrée avec succès !");
    } catch (err) {
      setEnrollStatus("error");
      setEnrollMessage(err.message || "Échec de l'enrôlement.");
      toast.error(err.message || "Échec de l'enrôlement.");
    }
  };

  /** Supprime définitivement les données biométriques (Article 17 du RGPD). */
  const deleteFace = async () => {
    if (!window.confirm("Supprimer définitivement votre visage et vos données biométriques ?")) return;
    setDeleting(true);
    try {
      await api.deleteFace(token);
      await refreshUser();
      toast.success("Vos données ont été supprimées définitivement.");
      setEnrollFile(null);
      setEnrollStatus("idle");
      setEnrollMessage("");
    } catch (err) {
      toast.error(err.message || "Échec de la suppression.");
    } finally {
      setDeleting(false);
    }
  };

  // True si une empreinte est déjà enregistrée (détecté au chargement ou après enrôlement)
  const faceAlreadyRegistered = enrollStatus === "registered";

  return (
    <div className="space-y-6 max-w-3xl">
      {/* ── Section consentement RGPD ── */}
      <Card title="Consentement RGPD" icon={ShieldCheck}>
        <div className="flex items-center justify-between mb-4">
          <span className="text-[13px] text-muted">Statut actuel</span>
          {user?.consent_given ? (
            <span className="rounded-full bg-success-bg text-success-text px-3 py-1 text-xs font-bold">
              Accordé
            </span>
          ) : (
            <span className="rounded-full bg-danger-bg text-danger-text px-3 py-1 text-xs font-bold">
              Non accordé
            </span>
          )}
        </div>

        <div className="border-l-4 border-primary bg-sidebar/60 rounded-r-lg px-4 py-3.5">
          <h4 className="text-[14px] font-bold text-primary mb-1.5">
            Politique de confidentialité des données biométriques
          </h4>
          <p className="text-[13px] text-muted leading-relaxed">
            En acceptant, vous autorisez SmartLearn Presence à générer une représentation
            vectorielle de votre visage (embedding) afin de valider automatiquement votre
            présence en cours.
            <br />
            <b className="text-body">Sécurité :</b> vos données sont chiffrées en base avec
            l'algorithme AES-256-GCM. Aucune photo n'est stockée au repos, seul le vecteur
            chiffré est conservé.
            <br />
            <b className="text-body">Droit à l'oubli :</b> vous pouvez retirer votre consentement
            et effacer vos données à tout moment d'un simple clic.
          </p>
        </div>

        <label className="mt-4 flex items-center gap-3 cursor-pointer select-none">
          <button
            type="button"
            onClick={toggleConsent}
            disabled={savingConsent}
            role="switch"
            aria-checked={Boolean(user?.consent_given)}
            className={`relative h-6 w-11 rounded-full transition-colors shrink-0 disabled:opacity-60 ${
              user?.consent_given ? "bg-primary" : "bg-line"
            }`}
          >
            <span
              className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-transform ${
                user?.consent_given ? "translate-x-5" : "translate-x-0.5"
              }`}
            />
          </button>
          <span className="text-[13px] text-body">
            J'accepte que mon visage soit analysé et converti en signature biométrique chiffrée
            pour la gestion de ma présence.
          </span>
        </label>
      </Card>

      {/* ── Section enrôlement (affichée uniquement si le consentement est accordé) ── */}
      {user?.consent_given && (
        <>
          <Card title="Enrôlement de votre visage de référence" icon={Fingerprint}>
            {faceAlreadyRegistered ? (
              /* ── Visage déjà enregistré : bloquer la webcam ── */
              <div className="flex flex-col items-center gap-4 py-6 text-center">
                <div className="w-16 h-16 rounded-full bg-success-bg flex items-center justify-center">
                  <CheckCircle2 size={30} className="text-success-text" />
                </div>
                <div>
                  <p className="text-[15px] font-bold text-ink">Visage déjà enregistré</p>
                  <p className="text-[13px] text-muted mt-1.5 max-w-sm">
                    Votre empreinte faciale est active et chiffrée. Vous êtes prêt à valider votre
                    présence en cours. Pour mettre à jour votre visage, supprimez d'abord l'entrée
                    actuelle ci-dessous.
                  </p>
                </div>
                {enrollMessage && (
                  <p className="text-[12px] text-success-text bg-success-bg rounded-lg px-3 py-2 w-full">
                    {enrollMessage}
                  </p>
                )}
              </div>
            ) : (
              /* ── Aucun visage enregistré : afficher la webcam ── */
              <>
                <p className="text-[13px] text-muted mb-5">
                  Pour être reconnu lors des cours, enregistrez d'abord une photo claire de votre
                  visage, bien éclairée et de face.
                </p>
                <ScanCapture
                  status={enrollStatus}
                  statusMessage={enrollMessage}
                  onCapture={(f) => {
                    setEnrollFile(f);
                    setEnrollStatus("ready");
                    setEnrollMessage("");
                  }}
                  onReset={() => {
                    setEnrollFile(null);
                    setEnrollStatus("idle");
                    setEnrollMessage("");
                  }}
                  onConfirm={registerFace}
                  confirmText="✓ Enregistrer mon visage"
                />
              </>
            )}
          </Card>

          {/* ── Section droit à l'oubli ── */}
          <Card title="Droit à l'oubli (Article 17 du RGPD)" icon={Trash2}>
            <p className="text-[13px] text-muted mb-4">
              Vous pouvez effacer définitivement vos données biométriques et révoquer votre
              consentement.
            </p>
            <button
              onClick={deleteFace}
              disabled={deleting}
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
