import { useState, useEffect, useCallback } from "react";
import { Bell, CheckCheck, ExternalLink, Clock, AlertTriangle, CheckCircle2, Info, XCircle, RefreshCw } from "lucide-react";
import { useNavigate } from "react-router-dom";
import Layout from "../components/Layout";
import Card from "../components/Card";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";

const TYPE_CONFIG = {
  info: { icon: Info, color: "text-blue-500", bg: "bg-blue-50 dark:bg-blue-900/20", border: "border-blue-200 dark:border-blue-800" },
  warning: { icon: AlertTriangle, color: "text-amber-500", bg: "bg-amber-50 dark:bg-amber-900/20", border: "border-amber-200 dark:border-amber-800" },
  success: { icon: CheckCircle2, color: "text-emerald-500", bg: "bg-emerald-50 dark:bg-emerald-900/20", border: "border-emerald-200 dark:border-emerald-800" },
  error: { icon: XCircle, color: "text-red-500", bg: "bg-red-50 dark:bg-red-900/20", border: "border-red-200 dark:border-red-800" },
};

export default function NotificationsPage() {
  const { token } = useAuth();
  const navigate = useNavigate();
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("all"); // "all" | "unread"

  const loadNotifications = useCallback(async () => {
    try {
      setLoading(true);
      const data = await api.getNotifications(token);
      if (data) {
        setNotifications(data.notifications || []);
        setUnreadCount(data.unread_count || 0);
      }
    } catch {
      /* silencieux */
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    loadNotifications();
    // Polling en temps réel toutes les 5 secondes
    const interval = setInterval(async () => {
      try {
        const data = await api.getNotifications(token);
        if (data) {
          setNotifications(data.notifications || []);
          setUnreadCount(data.unread_count || 0);
        }
      } catch { /* silencieux */ }
    }, 5000);
    return () => clearInterval(interval);
  }, [loadNotifications, token]);

  const handleMarkAsRead = async (id) => {
    try {
      await api.markNotificationRead(id, token);
      setNotifications((prev) =>
        prev.map((n) => (n.id === id ? { ...n, is_read: true } : n))
      );
      setUnreadCount((prev) => Math.max(0, prev - 1));
    } catch {
      /* silencieux */
    }
  };

  const handleMarkAllAsRead = async () => {
    try {
      await api.markAllNotificationsRead(token);
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
      setUnreadCount(0);
    } catch {
      /* silencieux */
    }
  };

  const handleItemClick = (notif) => {
    if (!notif.is_read) {
      handleMarkAsRead(notif.id);
    }
    if (notif.link) {
      navigate(notif.link);
    }
  };

  const filtered = notifications.filter((n) => (filter === "unread" ? !n.is_read : true));

  return (
    <Layout title="Notifications" breadcrumb="Vos alertes et messages">
      <div className="max-w-5xl mx-auto space-y-6">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-black text-slate-900 dark:text-white flex items-center gap-2.5">
              <span className="p-2 rounded-xl bg-primary/10 text-primary">
                <Bell size={24} />
              </span>
              Centre de Notifications
            </h1>
            <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
              Alertes de présence, publications de cours et gestion des pannes
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={loadNotifications}
              disabled={loading}
              className="px-3 py-2 text-xs font-semibold rounded-lg bg-slate-100 dark:bg-white/10 hover:bg-slate-200 dark:hover:bg-white/20 text-slate-700 dark:text-slate-200 flex items-center gap-1.5 transition"
            >
              <RefreshCw size={14} className={loading ? "animate-spin" : ""} />
              Actualiser
            </button>
            {unreadCount > 0 && (
              <button
                onClick={handleMarkAllAsRead}
                className="px-3.5 py-2 text-xs font-bold rounded-lg bg-primary text-white hover:bg-primary/90 flex items-center gap-1.5 shadow-sm transition"
              >
                <CheckCheck size={15} />
                Tout marquer comme lu ({unreadCount})
              </button>
            )}
          </div>
        </div>

        {/* Filtres */}
        <div className="flex items-center gap-2 border-b border-slate-200 dark:border-white/10 pb-3">
          <button
            onClick={() => setFilter("all")}
            className={`px-3.5 py-1.5 text-xs font-bold rounded-full transition ${
              filter === "all"
                ? "bg-slate-900 dark:bg-white text-white dark:text-slate-900"
                : "text-slate-500 hover:text-slate-800 dark:hover:text-white"
            }`}
          >
            Toutes ({notifications.length})
          </button>
          <button
            onClick={() => setFilter("unread")}
            className={`px-3.5 py-1.5 text-xs font-bold rounded-full transition flex items-center gap-1.5 ${
              filter === "unread"
                ? "bg-primary text-white"
                : "text-slate-500 hover:text-slate-800 dark:hover:text-white"
            }`}
          >
            Non lues
            {unreadCount > 0 && (
              <span className="w-4 h-4 rounded-full bg-white/20 text-white text-[10px] flex items-center justify-center font-black">
                {unreadCount}
              </span>
            )}
          </button>
        </div>

        {/* Liste */}
        {loading && notifications.length === 0 ? (
          <div className="py-20 text-center text-slate-400">
            <RefreshCw className="animate-spin mx-auto mb-3" size={28} />
            <p className="text-sm">Chargement des notifications...</p>
          </div>
        ) : filtered.length === 0 ? (
          <Card className="p-12 text-center text-slate-400 dark:text-slate-500">
            <Bell size={40} className="mx-auto mb-3 opacity-30" />
            <h3 className="font-bold text-slate-700 dark:text-slate-300">Aucune notification</h3>
            <p className="text-xs mt-1">Vous êtes parfaitement à jour !</p>
          </Card>
        ) : (
          <div className="space-y-3">
            {filtered.map((notif) => {
              const conf = TYPE_CONFIG[notif.type] || TYPE_CONFIG.info;
              const Icon = conf.icon;
              return (
                <div
                  key={notif.id}
                  onClick={() => handleItemClick(notif)}
                  className={`p-4 rounded-xl border transition-all cursor-pointer flex items-start gap-3.5 ${
                    notif.is_read
                      ? "bg-white dark:bg-white/5 border-slate-200 dark:border-white/10 opacity-75 hover:opacity-100"
                      : `${conf.bg} ${conf.border} shadow-sm ring-1 ring-primary/20`
                  }`}
                >
                  <div className={`p-2 rounded-lg ${conf.bg} ${conf.color} shrink-0 mt-0.5`}>
                    <Icon size={18} />
                  </div>

                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between gap-2">
                      <h4 className="text-sm font-bold text-slate-900 dark:text-white truncate">
                        {notif.title}
                      </h4>
                      <span className="text-[11px] text-slate-400 dark:text-slate-500 shrink-0 flex items-center gap-1">
                        <Clock size={11} />
                        {new Date(notif.created_at).toLocaleDateString("fr-FR", {
                          day: "numeric",
                          month: "short",
                          hour: "2-digit",
                          minute: "2-digit",
                        })}
                      </span>
                    </div>
                    <p className="text-xs text-slate-600 dark:text-slate-300 mt-1 leading-relaxed">
                      {notif.message}
                    </p>

                    {notif.link && (
                      <div className="mt-2.5 flex items-center gap-1 text-[11px] font-bold text-primary hover:underline">
                        <span>Voir la page concernée</span>
                        <ExternalLink size={12} />
                      </div>
                    )}
                  </div>

                  {!notif.is_read && (
                    <span className="w-2.5 h-2.5 rounded-full bg-primary shrink-0 mt-2" />
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </Layout>
  );
}
