import { useCallback, useEffect, useState } from "react";
import {
  Rocket,
  ScanFace,
  ShieldCheck,
  Lock,
  Trash2,
  AlertTriangle,
  Fingerprint,
} from "lucide-react";
import Layout from "../components/Layout";
import Card from "../components/Card";
import ScanCapture from "../components/ScanCapture";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { api } from "../lib/api";

export default function StudentSpace() {
  const [tab, setTab] = useState("join");
  const { user } = useAuth();

  return (
    <Layout title="Espace étudiant" breadcrumb="Rejoindre un cours & RGPD">
      <div className="flex rounded-lg border border-line p-1 mb-6 bg-sidebar w-fit">
        {[
          ["join", "Rejoindre un cours", Rocket],
          ["rgpd", "Empreinte faciale & RGPD", Lock],
        ].map(([key, label, Icon]) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`flex items-center gap-2 rounded-md px-4 py-2 text-[13px] font-bold transition-colors ${
              tab === key ? "bg-white shadow-card text-primary" : "text-muted"
            }`}
          >
            <Icon size={15} /> {label}
          </button>
        ))}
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

  useEffect(() => {
    if (!consentGiven) return;
    (async () => {
      try {
        const data = await api.activeSessions(token);
        setSessions(data);
        if (data.length) setSelected(data[0].id);
      } catch {
        toast.error("Erreur de récupération des cours actifs.");
        setSessions([]);
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [consentGiven]);

  const confirmJoin = async () => {
    if (!file || !selected) return;
    setStatus("scanning");
    setMessage("Analyse faciale et validation en cours…");
    try {
      const res = await api.joinSession(selected, file, token);
      setStatus("success");
      setMessage(res.message || "Présence validée avec succès !");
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

  return (
    <div className="grid lg:grid-cols-[1.1fr_1fr] gap-6">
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

            <div className="mt-6 rounded-lg bg-sidebar/60 border border-line px-4 py-3.5 text-[13px] text-muted">
              Prenez une photo de votre visage (webcam ou fichier) pour enregistrer votre
              présence à ce cours.
            </div>
          </>
        )}
      </Card>

      {sessions?.length > 0 && (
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
          />
          {file && status !== "scanning" && status !== "success" && (
            <button
              onClick={confirmJoin}
              className="mt-5 w-full rounded-lg bg-primary py-2.5 text-sm font-bold text-white hover:bg-primary-dark transition-colors"
            >
              Valider ma présence
            </button>
          )}
        </Card>
      )}
    </div>
  );
}

function RgpdTab() {
  const { user, token, refreshUser } = useAuth();
  const toast = useToast();
  const [savingConsent, setSavingConsent] = useState(false);
  const [enrollFile, setEnrollFile] = useState(null);
  const [enrollStatus, setEnrollStatus] = useState("idle");
  const [enrollMessage, setEnrollMessage] = useState("");
  const [deleting, setDeleting] = useState(false);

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

  const registerFace = async () => {
    if (!enrollFile) return;
    setEnrollStatus("scanning");
    setEnrollMessage("Génération et chiffrement biométrique en cours…");
    try {
      await api.registerFace(enrollFile, token);
      setEnrollStatus("success");
      setEnrollMessage("Votre empreinte faciale de référence a été enregistrée et chiffrée avec succès !");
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
      setEnrollFile(null);
      setEnrollStatus("idle");
    } catch (err) {
      toast.error(err.message || "Échec de la suppression.");
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6 max-w-3xl">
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

      {user?.consent_given && (
        <>
          <Card title="Enrôlement de votre visage de référence" icon={Fingerprint}>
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
            />
            {enrollFile && enrollStatus !== "scanning" && enrollStatus !== "success" && (
              <button
                onClick={registerFace}
                className="mt-5 w-full rounded-lg bg-primary py-2.5 text-sm font-bold text-white hover:bg-primary-dark transition-colors"
              >
                Enregistrer mon visage de référence
              </button>
            )}
          </Card>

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
