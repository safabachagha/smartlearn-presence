import React, { useState } from "react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
  ReferenceArea,
} from "recharts";
import { TrendingUp } from "lucide-react";

// ─── Tooltip personnalisé ──────────────────────────────────────────────────────
function ClassTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const d = payload[0].payload;
  const score = d.score ?? d.avg_score ?? null;
  const isCritical = score !== null && score < 50;
  const color = score === null ? "#94a3b8"
    : score >= 80 ? "#22c55e"
    : score >= 70 ? "#84cc16"
    : score >= 60 ? "#f59e0b"
    : "#ef4444";

  return (
    <div
      className="rounded-xl shadow-2xl border text-xs px-3.5 py-2.5"
      style={{
        background: "rgba(15,23,42,0.92)",
        backdropFilter: "blur(12px)",
        borderColor: color,
        minWidth: 140,
      }}
    >
      <p className="font-extrabold text-white mb-1">
        ⏱ {d.label ?? `${d.minute} min`}
      </p>
      {score !== null ? (
        <p className="font-bold" style={{ color }}>
          Score classe : <span className="text-white">{score.toFixed(1)}</span> / 100
        </p>
      ) : (
        <p className="text-slate-400">Aucune donnée</p>
      )}
      {isCritical && (
        <p className="mt-1 text-amber-400 font-semibold text-[10px]">
          ⚠ Attention faible détectée
        </p>
      )}
    </div>
  );
}

// ─── Composant principal ───────────────────────────────────────────────────────
export default function EngagementTimelineChart({ data = [], height = 290, isSessionActive = false }) {
  const [hoveredIdx, setHoveredIdx] = useState(null);

  // Normalisation des données réelles uniquement — pas de données simulées
  const rawData = React.useMemo(() => {
    if (!data || data.length === 0) return [];
    return data
      .filter(d => d.score !== null && d.score !== undefined)
      .map((d, i) => ({
        minute: d.minute ?? d.t ?? i,
        score: d.score ?? d.avg_score ?? null,
        label: d.label ?? (d.minute != null ? `${d.minute} min` : `T+${i}`),
        is_critical: (d.score ?? d.avg_score ?? 100) < 50,
        has_alert: d.has_alert ?? false,
      }));
  }, [data]);

  // Zones grisées (baisse prolongée sous 50%)
  const shadedZones = React.useMemo(() => {
    const zones = [];
    let start = null;
    rawData.forEach((d) => {
      if (d.is_critical) {
        if (start === null) start = d.minute;
      } else {
        if (start !== null) {
          if (d.minute - start >= 3) zones.push({ x1: start, x2: d.minute });
          start = null;
        }
      }
    });
    if (start !== null) zones.push({ x1: start, x2: rawData[rawData.length - 1]?.minute });
    return zones;
  }, [rawData]);

  const hasData = rawData.length > 0;
  const lastScore = rawData[rawData.length - 1]?.score ?? null;
  const avgScore = hasData
    ? Math.round(rawData.reduce((s, d) => s + (d.score ?? 0), 0) / rawData.length)
    : null;
  const color = lastScore === null ? "#94a3b8"
    : lastScore >= 80 ? "#22c55e"
    : lastScore >= 70 ? "#84cc16"
    : lastScore >= 60 ? "#f59e0b"
    : "#ef4444";

  // État vide
  if (!hasData) {
    return (
      <div className="relative w-full bg-white rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">
        <div className="flex flex-col items-center justify-center py-16 text-slate-400">
          <TrendingUp size={32} className="mb-3 opacity-30" />
          <p className="text-sm font-semibold">Aucune donnée d'engagement enregistrée</p>
          <p className="text-xs mt-1">{isSessionActive ? "Les données apparaîtront dès que les étudiants enverront des frames webcam." : "La séance est terminée — aucune frame d'engagement capturée."}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="relative w-full bg-white rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">

      {/* ── En-tête ────────────────────────────────────────────────────────── */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 px-5 pt-4 pb-2">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center shrink-0">
            <TrendingUp size={17} />
          </div>
          <div>
            <h4 className="text-sm font-extrabold text-slate-900 leading-none">
              Niveau d'attention de la classe
            </h4>
            <p className="text-[11px] text-slate-400 font-medium mt-0.5">
              Score moyen en temps réel · toute la promotion
            </p>
          </div>
        </div>

        {/* Indicateur live + score instantané */}
        <div className="flex items-center gap-3 shrink-0">
          {isSessionActive && (
            <span className="flex items-center gap-1.5 text-[11px] font-bold text-emerald-700 bg-emerald-50 border border-emerald-200 px-2.5 py-1 rounded-full">
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse inline-block" />
              En direct
            </span>
          )}
          {!isSessionActive && hasData && (
            <span className="flex items-center gap-1.5 text-[11px] font-bold text-slate-500 bg-slate-100 border border-slate-200 px-2.5 py-1 rounded-full">
              ✓ Séance terminée
            </span>
          )}
          {lastScore !== null && (
            <div
              className="rounded-xl px-3 py-1.5 text-xs font-black text-white shadow-sm"
              style={{ background: color }}
            >
              {lastScore.toFixed(0)} / 100
            </div>
          )}
          {avgScore !== null && (
            <div className="text-right">
              <span className="text-[10px] text-slate-400 font-semibold uppercase block">Moy. séance</span>
              <span className="text-sm font-extrabold" style={{ color }}>{avgScore}%</span>
            </div>
          )}
        </div>
      </div>

      {/* ── Légende compacte ───────────────────────────────────────────────── */}
      <div className="flex items-center gap-4 px-5 pb-2 text-[11px] font-semibold text-slate-500">
        <span className="flex items-center gap-1.5">
          <span className="inline-block w-6 h-0.5 rounded-full bg-indigo-500" />
          Score d'engagement
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block w-6 h-0 border-t-2 border-dashed border-rose-400" />
          Seuil d'alerte (50%)
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block w-4 h-3 rounded bg-rose-100 border border-rose-300" />
          Décrochage
        </span>
      </div>

      {/* ── Graphique ─────────────────────────────────────────────────────── */}
      <div style={{ width: "100%", height }}>
        <ResponsiveContainer>
          <AreaChart
            data={rawData}
            margin={{ top: 8, right: 24, left: -8, bottom: 4 }}
            onMouseLeave={() => setHoveredIdx(null)}
          >
            <defs>
              <linearGradient id="classEngGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%"  stopColor="#6366f1" stopOpacity={0.35} />
                <stop offset="55%" stopColor="#a5b4fc" stopOpacity={0.12} />
                <stop offset="100%" stopColor="#6366f1" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="classEngGradCritical" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%"  stopColor="#ef4444" stopOpacity={0.3} />
                <stop offset="100%" stopColor="#ef4444" stopOpacity={0} />
              </linearGradient>
            </defs>

            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" vertical={false} />

            <XAxis
              dataKey="label"
              tick={{ fontSize: 10, fill: "#94a3b8", fontWeight: 600 }}
              axisLine={false}
              tickLine={false}
              interval={Math.max(0, Math.floor(rawData.length / 8) - 1)}
            />
            <YAxis
              domain={[0, 100]}
              ticks={[0, 20, 40, 60, 80, 100]}
              tick={{ fontSize: 10, fill: "#94a3b8" }}
              axisLine={false}
              tickLine={false}
              width={30}
            />

            <Tooltip content={<ClassTooltip />} cursor={{ stroke: "#6366f1", strokeWidth: 1.5, strokeDasharray: "4 3" }} />

            {/* Zones de décrochage */}
            {shadedZones.map((z, i) => (
              <ReferenceArea
                key={i}
                x1={`${z.x1} min`}
                x2={`${z.x2} min`}
                y1={0}
                y2={100}
                fill="#fca5a5"
                fillOpacity={0.18}
              />
            ))}

            {/* Ligne de seuil 50% */}
            <ReferenceLine
              y={50}
              stroke="#f87171"
              strokeWidth={1.5}
              strokeDasharray="6 4"
              label={{ value: "Seuil 50%", fill: "#ef4444", fontSize: 10, fontWeight: 700, position: "insideTopRight", dx: -4 }}
            />

            {/* Zone verte "excellente" */}
            <ReferenceArea y1={80} y2={100} fill="#bbf7d0" fillOpacity={0.1} />

            {/* Courbe principale d'engagement */}
            <Area
              type="monotoneX"
              dataKey="score"
              name="Score d'engagement"
              stroke="#6366f1"
              strokeWidth={2.5}
              fill="url(#classEngGrad)"
              dot={false}
              activeDot={(props) => {
                const { cx, cy, payload } = props;
                return (
                  <circle
                    key={`dot-${payload.minute}`}
                    cx={cx}
                    cy={cy}
                    r={5}
                    fill={payload.is_critical ? "#ef4444" : "#6366f1"}
                    stroke="#ffffff"
                    strokeWidth={2}
                  />
                );
              }}
              isAnimationActive
              animationDuration={800}
              animationEasing="ease-out"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* Bande de statut en bas */}
      <div
        className="mx-5 mb-4 mt-1 rounded-xl px-4 py-2 flex items-center justify-between"
        style={{ background: `${color}12`, border: `1px solid ${color}30` }}
      >
        <span className="text-[11px] font-bold" style={{ color }}>
          {lastScore === null ? "En attente de données…"
            : lastScore >= 80 ? "🟢 Classe très attentive — Excellent niveau"
            : lastScore >= 70 ? "🟡 Bon niveau d'attention global"
            : lastScore >= 60 ? "🟠 Attention modérée — Restez vigilant"
            : "🔴 Décrochage détecté — Intervention recommandée"}
        </span>
        <span className="text-[10px] text-slate-400 font-semibold">
          {rawData.length} mesure(s) · {isSessionActive ? "Mise à jour auto." : "Données de la séance"}
        </span>
      </div>
    </div>
  );
}
