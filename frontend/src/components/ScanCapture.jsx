import { useCallback, useEffect, useRef, useState } from "react";
import { Camera, Upload, RotateCcw, CheckCircle2, XCircle, ScanFace } from "lucide-react";

const RING = {
  idle: "border-line",
  ready: "border-primary/40",
  scanning: "border-primary",
  success: "border-success",
  error: "border-danger",
};

/**
 * Capture d'une photo de visage — par webcam (avec viseur + animation de scan)
 * ou par téléversement de fichier en repli. Utilisé pour l'enrôlement biométrique
 * et pour le pointage de présence.
 */
export default function ScanCapture({ status = "idle", statusMessage, onCapture, onReset, disabled, onConfirm, confirmText }) {
  const [mode, setMode] = useState("camera");
  const [streamActive, setStreamActive] = useState(false);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [camError, setCamError] = useState("");
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);

  const stopStream = useCallback(() => {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    setStreamActive(false);
  }, []);

  const startStream = useCallback(async () => {
    setCamError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user", width: 480, height: 480 },
        audio: false,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setStreamActive(true);
    } catch (err) {
      setCamError("Caméra indisponible ou permission refusée. Utilisez le téléversement.");
      setMode("upload");
    }
  }, []);

  useEffect(() => {
    if (mode === "camera" && !previewUrl) startStream();
    if (mode === "upload") stopStream();
    return () => stopStream();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode]);

  const handleShoot = () => {
    if (!videoRef.current || !canvasRef.current) return;
    const video = videoRef.current;
    const canvas = canvasRef.current;
    const size = Math.min(video.videoWidth, video.videoHeight);
    canvas.width = size;
    canvas.height = size;
    const ctx = canvas.getContext("2d");
    ctx.translate(size, 0);
    ctx.scale(-1, 1); // effet miroir naturel
    ctx.drawImage(
      video,
      (video.videoWidth - size) / 2,
      (video.videoHeight - size) / 2,
      size,
      size,
      0,
      0,
      size,
      size
    );
    canvas.toBlob(
      (blob) => {
        const file = new File([blob], `capture-${Date.now()}.jpg`, { type: "image/jpeg" });
        setPreviewUrl(URL.createObjectURL(blob));
        stopStream();
        onCapture(file);
      },
      "image/jpeg",
      0.92
    );
  };

  const handleFile = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setPreviewUrl(URL.createObjectURL(file));
    onCapture(file);
  };

  const retake = () => {
    setPreviewUrl(null);
    onReset?.();
    if (mode === "camera") startStream();
  };

  const showViewfinder = mode === "camera" && !previewUrl;
  const ringClass = RING[status] || RING.idle;

  return (
    <div className="flex flex-col items-center gap-4">
      {!previewUrl && (
        <div className="flex rounded-lg border border-line p-1 bg-sidebar text-[13px] font-medium">
          <button
            type="button"
            onClick={() => setMode("camera")}
            className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 transition-colors ${
              mode === "camera" ? "bg-white shadow-card text-ink" : "text-muted"
            }`}
          >
            <Camera size={14} /> Webcam
          </button>
          <button
            type="button"
            onClick={() => setMode("upload")}
            className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 transition-colors ${
              mode === "upload" ? "bg-white shadow-card text-ink" : "text-muted"
            }`}
          >
            <Upload size={14} /> Fichier
          </button>
        </div>
      )}

      <div
        className={`relative h-64 w-64 rounded-2xl border-2 bg-ink/95 overflow-hidden transition-colors duration-300 ${ringClass}`}
      >
        {/* Aperçu capturé */}
        {previewUrl && (
          <img src={previewUrl} alt="Capture du visage" className="h-full w-full object-cover" />
        )}

        {/* Flux webcam */}
        {!previewUrl && mode === "camera" && (
          <video
            ref={videoRef}
            muted
            playsInline
            className="h-full w-full object-cover -scale-x-100"
          />
        )}

        {/* État repli téléversement */}
        {!previewUrl && mode === "upload" && (
          <label className="flex h-full w-full cursor-pointer flex-col items-center justify-center gap-2 text-white/70">
            <ScanFace size={40} strokeWidth={1.5} />
            <span className="text-xs">Cliquez pour choisir une photo</span>
            <input type="file" accept="image/png, image/jpeg" onChange={handleFile} className="hidden" />
          </label>
        )}

        {/* Viseur biométrique */}
        {showViewfinder && streamActive && (
          <>
            <div className="pointer-events-none absolute inset-6 rounded-xl border border-white/35" />
            {["-top-px -left-px border-t-2 border-l-2", "-top-px -right-px border-t-2 border-r-2", "-bottom-px -left-px border-b-2 border-l-2", "-bottom-px -right-px border-b-2 border-r-2"].map(
              (pos, i) => (
                <span key={i} className={`pointer-events-none absolute h-6 w-6 ${pos} border-primary rounded-sm m-4`} />
              )
            )}
          </>
        )}

        {/* Animation de scan pendant le traitement */}
        {status === "scanning" && (
          <div className="pointer-events-none absolute inset-0 overflow-hidden">
            <div className="absolute inset-x-0 h-16 bg-gradient-to-b from-primary/0 via-primary/40 to-primary/0 animate-scanline" />
          </div>
        )}

        {/* Confirmation succès / erreur */}
        {(status === "success" || status === "error") && (
          <div className="absolute inset-0 flex items-center justify-center bg-black/40">
            {status === "success" ? (
              <CheckCircle2 size={56} className="text-success" strokeWidth={1.6} />
            ) : (
              <XCircle size={56} className="text-danger" strokeWidth={1.6} />
            )}
          </div>
        )}
      </div>

      <canvas ref={canvasRef} className="hidden" />

      {camError && <p className="text-xs text-danger-text text-center max-w-[240px]">{camError}</p>}
      {statusMessage && (
        <p
          className={`text-[13px] font-medium text-center max-w-[260px] ${
            status === "error" ? "text-danger-text" : status === "success" ? "text-success-text" : "text-muted"
          }`}
        >
          {statusMessage}
        </p>
      )}

      <div className="flex justify-center gap-3">
        {!previewUrl && mode === "camera" && streamActive && (
          <button
            type="button"
            disabled={disabled}
            onClick={handleShoot}
            className="flex items-center justify-center gap-2 rounded-lg bg-primary px-6 py-2.5 text-sm font-bold text-white hover:bg-primary-dark transition-colors disabled:opacity-50"
          >
            <Camera size={18} /> Capturer
          </button>
        )}
        {previewUrl && status !== "scanning" && (
          <>
            <button
              type="button"
              onClick={retake}
              className="flex items-center justify-center gap-2 rounded-lg border border-line px-5 py-2.5 text-sm font-bold text-body hover:bg-sidebar transition-colors"
            >
              <RotateCcw size={16} /> Reprendre
            </button>
            {onConfirm && status !== "success" && (
              <button
                type="button"
                disabled={disabled}
                onClick={onConfirm}
                className="flex items-center justify-center gap-2 rounded-lg bg-primary px-6 py-2.5 text-sm font-bold text-white hover:bg-primary-dark transition-colors disabled:opacity-50"
              >
                {confirmText || "Valider"}
              </button>
            )}
          </>
        )}
      </div>
    </div>
  );
}
