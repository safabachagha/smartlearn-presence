import { useEffect, useState, useRef, memo } from "react";
import {
  Activity, AlertOctagon, ScanFace, Eye, Brain, WifiOff, TrendingUp, CheckCircle2, ShieldAlert, Shield
} from "lucide-react";
import { api } from "../lib/api";

// ─── Gauge circulaire premium animée ─────────────────────────────────────────
function CircularGauge({ score, size = 130, strokeWidth = 11, color: colorProp }) {
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const progress = Math.min(Math.max(score, 0), 100);
  const offset = circumference - (progress / 100) * circumference;

  const color = colorProp ?? (
    progress >= 80 ? "#22c55e" :
    progress >= 70 ? "#4ade80" :
    progress >= 60 ? "#f59e0b" :
    progress >= 40 ? "#f97316" :
    "#ef4444"
  );

  return (
    <div className="relative flex items-center justify-center shrink-0" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90 filter drop-shadow-sm">
        <circle
          cx={size / 2} cy={size / 2} r={radius}
          fill="none" stroke="#f1f5f9" strokeWidth={strokeWidth}
        />
        <circle
          cx={size / 2} cy={size / 2} r={radius}
          fill="none" stroke={color} strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          style={{ transition: "stroke-dashoffset 0.8s ease-in-out, stroke 0.5s ease" }}
        />
      </svg>
      <div className="absolute flex flex-col items-center justify-center">
        <span className="text-3xl font-black tracking-tight" style={{ color }}>{Math.round(progress)}</span>
        <span className="text-[10px] uppercase font-bold text-gray-400 tracking-wider">/ 100 pts</span>
      </div>
    </div>
  );
}

// ─── Historique des 20 dernières mesures en petits carrés colorés ───────────
function RecentHistoryBars({ history }) {
  if (!history || history.length === 0) return null;

  return (
    <div className="w-full bg-slate-50/80 rounded-xl p-3.5 border border-slate-200/60">
      <div className="flex items-center justify-between text-xs font-bold text-slate-700 mb-2">
        <span className="flex items-center gap-1.5 text-indigo-600">
          <TrendingUp size={14} /> Évolution récente (dernières mesures)
        </span>
        <span className="text-[11px] text-slate-400 font-medium">{history.length} mesure{history.length > 1 ? "s" : ""}</span>
      </div>

      <div className="flex items-end gap-1.5 h-10 pt-1">
        {history.map((pt, i) => {
          const h = Math.max(8, (pt.score / 100) * 36);
          const col = pt.score >= 80 ? "#22c55e"
            : pt.score >= 70 ? "#4ade80"
            : pt.score >= 60 ? "#f59e0b"
            : pt.score >= 40 ? "#f97316"
            : "#ef4444";
          return (
            <div
              key={i}
              className="flex-1 rounded-md transition-all duration-500 hover:scale-105"
              style={{
                height: h,
                backgroundColor: col,
                opacity: 0.7 + (i / history.length) * 0.3,
              }}
              title={`Mesure ${i + 1} : ${pt.score.toFixed(1)}/100`}
            />
          );
        })}
      </div>

      <div className="flex justify-between text-[10px] text-slate-400 mt-1.5 font-medium">
        <span>-{history.length * 5}s</span>
        <span>maintenant</span>
      </div>
    </div>
  );
}

// ─── Composant principal de suivi d'engagement ────────────
function EngagementWebcamTrackerComponent({ sessionId, token, onHistoryChange }) {
  const streamRef = useRef(null);
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const [active, setActive] = useState(false);
  const [cameraError, setCameraError] = useState(false);
  const [metrics, setMetrics] = useState(null);
  const [alertActive, setAlertActive] = useState(false);
  const [alertDismissed, setAlertDismissed] = useState(false);
  const [history, setHistory] = useState([]);
  const [frameCount, setFrameCount] = useState(0);
  const [isAnonymized, setIsAnonymized] = useState(false);

  useEffect(() => {
    let stream = null;
    let interval = null;

    const startCamera = async () => {
      setCameraError(false);
      // Si le flux existe déjà et est actif, ne pas réinitialiser
      if (streamRef.current && streamRef.current.active) {
        if (videoRef.current && !videoRef.current.srcObject) {
          videoRef.current.srcObject = streamRef.current;
          videoRef.current.play().catch(() => {});
        }
        return;
      }
      try {
        try {
          stream = await navigator.mediaDevices.getUserMedia({
            video: { width: { ideal: 640 }, height: { ideal: 480 } },
            audio: false,
          });
        } catch {
          stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
        }
        streamRef.current = stream;

        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          await videoRef.current.play().catch(() => {});
        }
        setActive(true);
        setCameraError(false);

        let isSending = false;   // Garde anti-chevauchement de requêtes
        interval = setInterval(() => {
          if (!videoRef.current || !canvasRef.current || isSending) return;
          // Vérifier que la vidéo est bien active et lisible
          if (videoRef.current.readyState < 2) return;
          const canvas = canvasRef.current;
          canvas.width = 320; canvas.height = 240;
          const ctx = canvas.getContext("2d");
          ctx.drawImage(videoRef.current, 0, 0, 320, 240);
          // Détection automatique : WebP si supporté, sinon fallback JPEG
          const isWebPSupported = (() => {
            try {
              return canvas.toDataURL("image/webp").startsWith("data:image/webp");
            } catch {
              return false;
            }
          })();
          const mimeType = isWebPSupported ? "image/webp" : "image/jpeg";
          const fileExt = isWebPSupported ? "webp" : "jpg";
          const quality = isWebPSupported ? 0.75 : 0.85;

          canvas.toBlob(async (blob) => {
            if (!blob || isSending) return;
            isSending = true;
            const f = new File([blob], `frame-${Date.now()}.${fileExt}`, { type: mimeType });
            try {
              console.log("[Tracker] Envoi frame à /engagement/frame, session:", sessionId);
              const res = await api.sendEngagementFrame(sessionId, f, token);
              console.log("[Tracker] Réponse reçue:", res?.engagement_score, res?.emotion_label);
              if (res) {
                setMetrics(res);
                if (res.service_down) {
                  setAlertActive(false);
                } else {
                  // Une fois déclenchée, l'alerte reste visible jusqu'à ce que l'étudiant la ferme
                  if (res.alert_triggered) {
                    setAlertActive(true);
                    setAlertDismissed(false);
                  }
                }
                setFrameCount((c) => c + 1);
                if (!res.service_down && res.engagement_score !== null && res.engagement_score !== undefined) {
                  setHistory((prev) => {
                    const next = [...prev, { t: prev.length + 1, score: res.engagement_score ?? 0, level: res.engagement_level ?? 1 }];
                    const sliced = next.slice(-20);
                    if (onHistoryChange) onHistoryChange(sliced);
                    return sliced;
                  });
                }
              }
            } catch (err) {
              console.error("[Tracker] Erreur envoi frame:", err?.message || err);
            } finally {
              isSending = false;
            }
          }, mimeType, quality);
        }, 5000);
      } catch (err) {
        console.error("Erreur acces webcam:", err);
        setActive(false);
        setCameraError(true);
      }
    };

    startCamera();
    return () => {
      if (interval) clearInterval(interval);
      if (stream) stream.getTracks().forEach((t) => t.stop());
    };
  }, [sessionId, token]);

  const score = metrics?.engagement_score ?? null;
  const temporalReady = metrics?.temporal_ready ?? false;
  const emotion = metrics?.emotion ?? null;

  function engagementColor(s) {
    if (s >= 80) return "#22c55e";
    if (s >= 70) return "#4ade80";
    if (s >= 60) return "#f59e0b";
    if (s >= 40) return "#f97316";
    return "#ef4444";
  }
  function engagementLabel(s) {
    if (s >= 80) return "Excellente attention";
    if (s >= 70) return "Bonne attention";
    if (s >= 60) return "Attention Moyenne";
    if (s >= 40) return "Attention Faible";
    return "Attention Critique";
  }

  const gaugeColor = score !== null ? engagementColor(score) : "#94a3b8";
  const gaugeLabel = score !== null ? engagementLabel(score) : "En attente de données";
  const nearThreshold = score !== null && score >= 50 && score < 57;

  const emotionEmojis = {
    happy: "😊", neutral: "😐", surprise: "😲", anger: "😠",
    sad: "😢", fear: "😨", disgust: "🤢", contempt: "😒", absent: "👁️",
  };
  const emotionEmoji = emotionEmojis[emotion?.dominant] ?? "🤔";

  return (
    <div className="flex flex-col gap-5 bg-gradient-to-b from-white to-slate-50/50 p-2 rounded-2xl">
      {/* Bannière Scénario 1 : Mode Résilience (Panne IA) */}
      {metrics?.service_down && (
        <div className="flex items-center gap-3 rounded-2xl bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 p-4 shadow-sm">
          <ScanFace size={24} className="text-indigo-600 shrink-0 animate-pulse" />
          <div className="flex-1">
            <p className="text-sm font-extrabold text-indigo-950">🛡️ Mode Résilience Actif · Service d'analyse IA en pause</p>
            <p className="text-xs text-indigo-700 mt-0.5">
              Le microservice d'analyse du regard est temporairement indisponible. <b>Votre présence au cours reste bien validée et comptabilisée.</b>
            </p>
          </div>
        </div>
      )}

      {/* Bannière Alerte Critique (seulement si IA en ligne) */}
      {alertActive && !alertDismissed && !metrics?.service_down && (
        <div className="flex items-center gap-3 rounded-2xl bg-gradient-to-r from-red-50 to-rose-100 border border-red-200 p-4 shadow-sm">
          <AlertOctagon size={24} className="text-red-600 shrink-0" />
          <div className="flex-1">
            <p className="text-sm font-extrabold text-red-800">⚠️ Alerte Baisse d'Attention Prolongée</p>
            <p className="text-xs text-red-600 mt-0.5">
              Votre score est resté sous 50% pendant 5 minutes. Une notification a été transmise à l'enseignant.
            </p>
          </div>
          <button
            onClick={() => setAlertDismissed(true)}
            className="shrink-0 text-red-400 hover:text-red-700 transition-colors p-1 rounded-lg hover:bg-red-100"
            title="Fermer"
          >
            ✕
          </button>
        </div>
      )}

      {/* Bannière Proximité Seuil */}
      {nearThreshold && !alertActive && (
        <div className="flex items-center gap-3 rounded-2xl bg-amber-50/90 border border-amber-200 p-3.5 shadow-sm">
          <ShieldAlert size={20} className="text-amber-600 shrink-0" />
          <p className="text-xs font-semibold text-amber-800">
            Zone de vigilance : Votre score ({score?.toFixed(1)}%) se rapproche du seuil d'alerte (50%). Réorientez votre regard vers le cours.
          </p>
        </div>
      )}

      {/* Grid Principal : Webcam à gauche + Dashboard Métriques à droite */}
      <div className="grid grid-cols-1 lg:grid-cols-[380px_1fr] gap-6 items-start">
        
        {/* COLONNE GAUCHE : WEBCAM VIDEO + CASE NIVEAU D'ATTENTION EN DESSOUS */}
        <div className="flex flex-col gap-3">
          <div className="relative w-full h-[200px] sm:h-[230px] rounded-2xl bg-slate-950 overflow-hidden shadow-md border-2 transition-all duration-500"
            style={{ borderColor: gaugeColor }}>
            
            {cameraError ? (
              <div className="flex flex-col items-center justify-center h-full p-4 text-center gap-2">
                <WifiOff size={32} className="text-slate-400" />
                <p className="text-xs text-slate-300 font-semibold">Flux vidéo indisponible</p>
                <button
                  type="button"
                  onClick={() => window.location.reload()}
                  className="mt-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 px-4 py-2 text-xs font-bold text-white transition-all shadow-md"
                >
                  Activer la caméra
                </button>
              </div>
            ) : (
              <>
                <video ref={videoRef} muted playsInline className={`h-full w-full object-cover -scale-x-100 transition-all duration-300 ${isAnonymized ? "filter blur-md" : ""}`} />
                {/* Coins de cadrage */}
                <div className="absolute top-2 left-2 w-4 h-4 border-t-2 border-l-2 border-indigo-400/80 rounded-tl-sm pointer-events-none" />
                <div className="absolute top-2 right-2 w-4 h-4 border-t-2 border-r-2 border-indigo-400/80 rounded-tr-sm pointer-events-none" />
                <div className="absolute bottom-2 left-2 w-4 h-4 border-b-2 border-l-2 border-indigo-400/80 rounded-bl-sm pointer-events-none" />
                <div className="absolute bottom-2 right-2 w-4 h-4 border-b-2 border-r-2 border-indigo-400/80 rounded-br-sm pointer-events-none" />
              </>
            )}

            {/* Badge Status (Top Right) sans mention d'outil ni IA */}
            <div className="absolute top-3 right-3 flex items-center gap-2 rounded-full bg-slate-900/80 backdrop-blur-md px-3 py-1 text-[11px] font-bold text-white border border-white/10 shadow-lg">
              <span className="relative flex h-2.5 w-2.5">
                {active && <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />}
                <span className={`relative inline-flex rounded-full h-2.5 w-2.5 ${active ? "bg-emerald-500" : "bg-slate-500"}`} />
              </span>
              {active ? "Caméra active" : "Connexion..."}
            </div>
          </div>
          <canvas ref={canvasRef} className="hidden" />

          {/* CASE NIVEAU D'ATTENTION : PLACÉE STRICTEMENT AU DESSOUS DE LA CAMÉRA */}
          <div className="w-full flex items-center justify-between rounded-xl bg-slate-900 px-4 py-3 text-white shadow-sm border border-slate-800">
            <span className="text-xs font-semibold text-slate-300">Niveau d'attention :</span>
            <span className="text-xs font-extrabold px-3 py-1 rounded-lg" style={{ backgroundColor: `${gaugeColor}33`, color: gaugeColor }}>
              {gaugeLabel}
            </span>
          </div>

          {/* Mini info d'analyse & Toggle Flou RGPD */}
          <div className="flex items-center justify-between text-[11px] text-slate-500 px-1 font-medium flex-wrap gap-2">
            <button
              type="button"
              onClick={() => setIsAnonymized(!isAnonymized)}
              title="Flouter le visage affiché pour respecter la vie privée (l'IA calcule en mémoire)"
              className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[10px] font-bold border transition-all ${
                isAnonymized
                  ? "bg-purple-100 text-purple-800 border-purple-300"
                  : "bg-slate-100 text-slate-600 border-slate-200 hover:bg-slate-200"
              }`}
            >
              <Shield size={11} className={isAnonymized ? "text-purple-600" : "text-slate-400"} />
              {isAnonymized ? "🎭 Flou actif" : "Masquer visage"}
            </button>
            <span>Fréquence d'analyse : <b>1 mesure / 5s</b></span>
            {frameCount > 0 && (
              <span className="bg-indigo-50 text-indigo-700 font-bold px-2.5 py-0.5 rounded-full border border-indigo-100">
                {frameCount} mesure{frameCount > 1 ? "s" : ""} traitée{frameCount > 1 ? "s" : ""}
              </span>
            )}
          </div>
        </div>

        {/* COLONNE DROITE : DASHBOARD DE MESURES & HISTORIQUE CARRÉS COLORÉS */}
        <div className="flex flex-col justify-between gap-5 bg-white p-5 rounded-2xl border border-slate-200/80 shadow-sm">
          
          <div className="flex flex-col items-center gap-5 pb-2 sm:flex-row sm:items-start sm:gap-6">
            {/* Jauge ronde globale */}
            <div className="flex flex-col items-center">
              <CircularGauge score={score ?? 0} size={125} strokeWidth={11} color={gaugeColor} />
            </div>

            {/* Métriques temps réel */}
            <div className="flex-1 flex flex-col gap-2.5 w-full">
              <div className="flex items-center justify-between mb-1">
                <h4 className="text-xs uppercase font-extrabold text-slate-400 tracking-wider">Métriques Temps Réel</h4>
                {!temporalReady && frameCount > 0 && (
                  <span className="text-[10px] font-bold text-amber-600 bg-amber-50 px-2 py-0.5 rounded-full animate-pulse border border-amber-200">
                    Calibration (30s)...
                  </span>
                )}
              </div>

              {/* Visage Détecté */}
              <div className="flex items-center justify-between text-xs p-2.5 rounded-xl bg-slate-50 border border-slate-100">
                <span className="flex items-center gap-2 font-semibold text-slate-700 shrink-0">
                  <ScanFace size={15} className="text-indigo-500" /> Visage détecté
                </span>
                <span className="font-extrabold text-slate-900 text-right">
                  {metrics?.presence_score !== undefined ? `${Math.round(metrics.presence_score * 100)}%` : "—"}
                </span>
              </div>

              {/* Regard & Alignement Écran */}
              <div className="flex items-center justify-between text-xs p-2.5 rounded-xl bg-slate-50 border border-slate-100">
                <span className="flex items-center gap-2 font-semibold text-slate-700 shrink-0">
                  <Eye size={15} className="text-sky-500" /> Direction du Regard
                </span>
                {metrics?.gaze && (metrics?.presence_score ?? 0) > 0.05 ? (
                  <span className={`font-bold px-2 py-0.5 rounded-md text-right ${metrics.gaze.on_screen ? "bg-emerald-100 text-emerald-700" : "bg-rose-100 text-rose-700"}`}>
                    {metrics.gaze.on_screen ? "✅ Sur l'écran" : "⚠️ Détourné"}
                  </span>
                ) : (
                  <span className="font-semibold text-slate-400 text-right">— Non mesurable</span>
                )}
              </div>

              {/* Émotion Dominante */}
              <div className="flex items-center justify-between text-xs p-2.5 rounded-xl bg-slate-50 border border-slate-100">
                <span className="flex items-center gap-2 font-semibold text-slate-700 shrink-0">
                  <Brain size={15} className="text-purple-500" /> Émotion Dominante
                </span>
                {emotion ? (
                  <span className="font-bold text-slate-800 capitalize flex items-center gap-1.5 text-right">
                    <span>{emotionEmoji}</span>
                    <span>{emotion.dominant === "neutral" ? "Neutre" : emotion.dominant}</span>
                  </span>
                ) : (
                  <span className="font-semibold text-slate-400 text-right">—</span>
                )}
              </div>
            </div>
          </div>

          {/* HISTORIQUE DE PETITS CARRÉS COLORÉS QUI CHANGENT AU FUR ET À MESURE */}
          <RecentHistoryBars history={history} />

        </div>
      </div>
    </div>
  );
}


const EngagementWebcamTracker = memo(EngagementWebcamTrackerComponent);
export default EngagementWebcamTracker;
