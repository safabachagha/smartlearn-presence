import React, { useState, useEffect } from "react";
import {
  X, BarChart2, CheckSquare, Square, Loader2, ArrowRight,
  TrendingUp, Users, Activity, AlertTriangle, Eye, Smile, Award
} from "lucide-react";
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis,
  CartesianGrid, Tooltip, Legend, Cell
} from "recharts";
import { api } from "../lib/api";

const COLORS = ["#6366f1", "#06b6d4", "#10b981", "#f59e0b", "#ec4899"];

export default function SessionCompareModal({ courses = [], token, onClose }) {
  const [selectedCourseId, setSelectedCourseId] = useState(courses[0]?.id || "");
  const [sessionsList, setSessionsList] = useState([]);
  const [selectedSessionIds, setSelectedSessionIds] = useState([]);
  const [loadingSessions, setLoadingSessions] = useState(false);
  const [comparing, setComparing] = useState(false);
  const [comparisonData, setComparisonData] = useState(null);

  // Charger les séances quand le cours sélectionné change
  useEffect(() => {
    async function loadSessions() {
      if (!token) return;
      setLoadingSessions(true);
      try {
        const historyRes = await api.sessionHistory(token, 1, 100);
        const items = historyRes?.items || historyRes || [];
        const filtered = selectedCourseId
          ? items.filter((s) => s.course_id === selectedCourseId)
          : items;
        setSessionsList(filtered);
        const defaultSel = filtered.slice(0, 3).map((s) => s.id);
        setSelectedSessionIds(defaultSel);
      } catch (err) {
        console.error("Erreur chargement séances:", err);
      } finally {
        setLoadingSessions(false);
      }
    }
    loadSessions();
  }, [selectedCourseId, token]);

  // Déclencher la comparaison
  useEffect(() => {
    async function runComparison() {
      if (selectedSessionIds.length < 2) {
        setComparisonData(null);
        return;
      }
      setComparing(true);
      try {
        const res = await api.compareSessions(selectedSessionIds, token);
        setComparisonData(res?.sessions || []);
      } catch (err) {
        console.error("Erreur comparaison:", err);
      } finally {
        setComparing(false);
      }
    }
    runComparison();
  }, [selectedSessionIds, token]);

  const toggleSession = (id) => {
    setSelectedSessionIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id].slice(-4)
    );
  };

  const chartData = (comparisonData || []).map((s) => ({
    name: s.title.length > 16 ? s.title.substring(0, 16) + "..." : s.title,
    fullTitle: s.title,
    "Présence (%)": s.presence_rate,
    "Attention (%)": s.global_engagement_score,
    "Regard centré (%)": s.gaze_focused_rate,
    Alertes: s.alerts_count,
    Quiz: s.quiz_avg_score || 0,
  }));

  const bestSession = (comparisonData || []).reduce((best, cur) => {
    return !best || cur.global_engagement_score > best.global_engagement_score ? cur : best;
  }, null);

  return (
    <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-sm flex items-center justify-center p-4 sm:p-6 overflow-y-auto">
      <div className="bg-white rounded-3xl border border-slate-200 max-w-4xl w-full shadow-2xl overflow-hidden my-auto max-h-[90vh] flex flex-col">
        
        {/* Header */}
        <div className="px-6 py-5 bg-gradient-to-r from-indigo-900 via-indigo-800 to-indigo-950 text-white flex items-center justify-between shrink-0">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-2xl bg-white/10 flex items-center justify-center border border-white/15">
              <BarChart2 size={20} className="text-indigo-300" />
            </div>
            <div>
              <h2 className="text-base font-black">Comparateur Analytique Entre Séances</h2>
              <p className="text-xs text-indigo-200/80">
                Analysez et comparez l\'attention, la présence et les alertes entre vos cours.
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-xl bg-white/10 hover:bg-white/20 text-white transition-colors"
          >
            <X size={18} />
          </button>
        </div>

        {/* Corps défilable */}
        <div className="p-6 space-y-6 overflow-y-auto flex-1">
          
          {/* Filtres */}
          <div className="bg-slate-50 p-4 rounded-2xl border border-slate-200 space-y-3">
            <div className="flex items-center justify-between flex-wrap gap-2">
              <label className="text-xs font-bold text-slate-700 flex items-center gap-1.5">
                <Users size={14} className="text-indigo-600" /> Filtrer par cours :
              </label>
              <select
                value={selectedCourseId}
                onChange={(e) => setSelectedCourseId(e.target.value)}
                className="rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-800 outline-none focus:border-indigo-500"
              >
                <option value="">-- Tous les cours --</option>
                {courses.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.title}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <p className="text-[11px] font-bold text-slate-500 mb-2">
                Sélectionnez 2 à 4 séances à comparer ({selectedSessionIds.length} sélectionnée(s)) :
              </p>
              {loadingSessions ? (
                <div className="py-4 flex items-center justify-center gap-2 text-xs text-slate-500">
                  <Loader2 size={14} className="animate-spin text-indigo-600" /> Chargement des séances...
                </div>
              ) : sessionsList.length === 0 ? (
                <p className="text-xs text-slate-400 py-2">Aucune séance disponible pour ce cours.</p>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2">
                  {sessionsList.map((s) => {
                    const isSelected = selectedSessionIds.includes(s.id);
                    return (
                      <button
                        key={s.id}
                        type="button"
                        onClick={() => toggleSession(s.id)}
                        className={`text-left p-2.5 rounded-xl border text-xs transition-all flex items-center gap-2.5 ${
                          isSelected
                            ? "bg-indigo-50 border-indigo-300 text-indigo-950 font-bold shadow-sm"
                            : "bg-white border-slate-200 text-slate-600 hover:bg-slate-100"
                        }`}
                      >
                        {isSelected ? (
                          <CheckSquare size={16} className="text-indigo-600 shrink-0" />
                        ) : (
                          <Square size={16} className="text-slate-400 shrink-0" />
                        )}
                        <span className="truncate flex-1">{s.title}</span>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          </div>

          {/* Résultats de comparaison */}
          {comparing ? (
            <div className="py-12 flex flex-col items-center justify-center gap-3">
              <Loader2 size={30} className="animate-spin text-indigo-600" />
              <p className="text-xs font-semibold text-slate-600">Calcul comparatif des métriques...</p>
            </div>
          ) : selectedSessionIds.length < 2 ? (
            <div className="py-10 text-center text-slate-400 text-xs border border-dashed rounded-2xl p-6">
              Veuillez cocher au moins 2 séances pour afficher les graphiques comparatifs.
            </div>
          ) : !comparisonData || comparisonData.length === 0 ? (
            <div className="py-10 text-center text-slate-400 text-xs">
              Aucune donnée d\'engagement enregistrée pour ces séances.
            </div>
          ) : (
            <div className="space-y-6">
              
              {/* Carte Highlight */}
              {bestSession && (
                <div className="p-4 bg-gradient-to-r from-amber-500/10 via-emerald-500/10 to-indigo-500/10 border border-emerald-200 rounded-2xl flex items-center justify-between flex-wrap gap-3">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-2xl bg-amber-500/20 text-amber-600 flex items-center justify-center shrink-0">
                      <Award size={22} />
                    </div>
                    <div>
                      <p className="text-xs font-bold text-slate-800">
                        Séance la plus attentive : <span className="text-indigo-700">{bestSession.title}</span>
                      </p>
                      <p className="text-[11px] text-slate-600">
                        Score d\'attention moyen : <strong>{bestSession.global_engagement_score}/100</strong> · Présence : <strong>{bestSession.presence_rate}%</strong>
                      </p>
                    </div>
                  </div>
                  <span className="text-[10px] font-black uppercase px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-800">
                    🏆 Meilleure performance
                  </span>
                </div>
              )}

              {/* Graphique Comparatif */}
              <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-3">
                <h3 className="text-xs font-extrabold text-slate-900 flex items-center gap-1.5">
                  <TrendingUp size={14} className="text-indigo-600" /> Comparaison Graphique
                </h3>
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                      <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#64748b" }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "#64748b" }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#ffffff",
                          borderRadius: "12px",
                          border: "1px solid #e2e8f0",
                          fontSize: "12px",
                        }}
                      />
                      <Legend wrapperStyle={{ fontSize: "11px", paddingTop: "10px" }} />
                      <Bar dataKey="Présence (%)" fill="#6366f1" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="Attention (%)" fill="#10b981" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="Regard centré (%)" fill="#06b6d4" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="Alertes" fill="#f43f5e" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Tableau Comparatif */}
              <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
                <table className="w-full text-xs text-left">
                  <thead className="bg-slate-50 text-slate-600 font-bold border-b border-slate-200">
                    <tr>
                      <th className="p-3">Séance</th>
                      <th className="p-3 text-center">Présence</th>
                      <th className="p-3 text-center">Attention Globale</th>
                      <th className="p-3 text-center">Regard Centré</th>
                      <th className="p-3 text-center">Alertes Décrochage</th>
                      <th className="p-3 text-center">Moyenne Quiz</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {comparisonData.map((s) => (
                      <tr key={s.session_id} className="hover:bg-slate-50/70 transition-colors">
                        <td className="p-3 font-bold text-slate-900">{s.title}</td>
                        <td className="p-3 text-center font-bold text-indigo-600">
                          {s.presence_rate}%
                        </td>
                        <td className="p-3 text-center">
                          <span
                            className="font-black px-2 py-0.5 rounded-lg text-[11px]"
                            style={{
                              backgroundColor: s.global_engagement_score >= 70 ? "#dcfce7" : s.global_engagement_score >= 50 ? "#fef9c3" : "#fee2e2",
                              color: s.global_engagement_score >= 70 ? "#15803d" : s.global_engagement_score >= 50 ? "#a16207" : "#b91c1c",
                            }}
                          >
                            {s.global_engagement_score} / 100
                          </span>
                        </td>
                        <td className="p-3 text-center text-slate-700">{s.gaze_focused_rate}%</td>
                        <td className="p-3 text-center">
                          <span
                            className={`font-bold px-2 py-0.5 rounded-full text-[11px] ${
                              s.alerts_count === 0 ? "bg-emerald-50 text-emerald-700" : "bg-rose-50 text-rose-700"
                            }`}
                          >
                            {s.alerts_count} alerte(s)
                          </span>
                        </td>
                        <td className="p-3 text-center text-purple-700 font-bold">
                          {s.quiz_avg_score !== null ? `${s.quiz_avg_score}%` : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

            </div>
          )}

        </div>

        {/* Footer */}
        <div className="px-6 py-4 bg-slate-50 border-t border-slate-200 flex justify-end shrink-0">
          <button
            onClick={onClose}
            className="px-5 py-2 rounded-xl bg-slate-200 hover:bg-slate-300 text-slate-800 text-xs font-bold transition-all"
          >
            Fermer
          </button>
        </div>

      </div>
    </div>
  );
}
