import { useEffect, useState } from "react";
import { Settings2, Save, Gauge, Timer, ScanFace } from "lucide-react";
import Layout from "../components/Layout";
import Card from "../components/Card";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { api } from "../lib/api";

const DEFAULTS = {
  recognition_threshold: 0.75,
  session_timeout_minutes: 90,
  engagement_scoring_enabled: true,
};

export default function SettingsPage() {
  const { token } = useAuth();
  const toast = useToast();
  const [config, setConfig] = useState(DEFAULTS);
  const [loaded, setLoaded] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const data = await api.getConfig(token);
        setConfig({ ...DEFAULTS, ...data });
      } catch {
        // Le point de terminaison /configs n'est pas encore implémenté côté
        // backend : on affiche les valeurs par défaut sans bloquer l'écran.
      } finally {
        setLoaded(true);
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const save = async () => {
    setSaving(true);
    try {
      await api.updateConfig(config, token);
      toast.success("Paramètres enregistrés avec succès.");
    } catch {
      toast.error("Le service de configuration n'est pas encore disponible côté serveur.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Layout title="Paramètres système" breadcrumb="Configuration">
      <Card
        title="Reconnaissance & séances"
        icon={Settings2}
        actions={
          <button
            onClick={save}
            disabled={!loaded || saving}
            className="flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-[13px] font-bold text-white hover:bg-primary-dark transition-colors disabled:opacity-60"
          >
            <Save size={14} /> {saving ? "Enregistrement…" : "Enregistrer"}
          </button>
        }
        className="max-w-2xl"
      >
        <div className="space-y-7">
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="flex items-center gap-2 text-[13px] font-semibold text-ink">
                <Gauge size={15} className="text-primary" /> Seuil de reconnaissance faciale
              </label>
              <span className="text-[13px] font-bold text-primary">
                {Math.round(config.recognition_threshold * 100)}%
              </span>
            </div>
            <input
              type="range"
              min="0.5"
              max="0.99"
              step="0.01"
              value={config.recognition_threshold}
              onChange={(e) => setConfig((c) => ({ ...c, recognition_threshold: Number(e.target.value) }))}
              className="w-full accent-primary"
            />
            <p className="mt-1.5 text-[12px] text-muted">
              Score de similarité minimal exigé pour valider une présence automatiquement.
            </p>
          </div>

          <div>
            <label className="flex items-center gap-2 text-[13px] font-semibold text-ink mb-1.5">
              <Timer size={15} className="text-primary" /> Durée maximale d'une séance (minutes)
            </label>
            <input
              type="number"
              min="15"
              max="240"
              value={config.session_timeout_minutes}
              onChange={(e) => setConfig((c) => ({ ...c, session_timeout_minutes: Number(e.target.value) }))}
              className="w-40 rounded-lg border border-line px-3 py-2 text-[14px] focus:border-primary transition-colors"
            />
          </div>

          <label className="flex items-center gap-3 cursor-pointer select-none">
            <button
              type="button"
              onClick={() => setConfig((c) => ({ ...c, engagement_scoring_enabled: !c.engagement_scoring_enabled }))}
              role="switch"
              aria-checked={config.engagement_scoring_enabled}
              className={`relative h-6 w-11 rounded-full transition-colors shrink-0 ${
                config.engagement_scoring_enabled ? "bg-primary" : "bg-line"
              }`}
            >
              <span
                className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-transform ${
                  config.engagement_scoring_enabled ? "translate-x-5" : "translate-x-0.5"
                }`}
              />
            </button>
            <span className="flex items-center gap-2 text-[13px] text-body">
              <ScanFace size={15} className="text-primary" /> Activer le score d'engagement en
              temps réel
            </span>
          </label>
        </div>
      </Card>
    </Layout>
  );
}
