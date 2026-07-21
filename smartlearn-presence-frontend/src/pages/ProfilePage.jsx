import { useState } from "react";
import { CheckCircle2, Mail, ShieldCheck, UserRound, CalendarDays, Edit2, X, Save } from "lucide-react";
import Layout from "../components/Layout";
import Card from "../components/Card";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { api } from "../lib/api";

export default function ProfilePage() {
  const { user, refreshUser, token } = useAuth();
  const toast = useToast();
  
  const [editingField, setEditingField] = useState(null); // 'name', 'email', or null
  const [editValue, setEditValue] = useState("");
  const [loading, setLoading] = useState(false);

  const handleEditClick = (field, currentValue) => {
    setEditingField(field);
    setEditValue(currentValue);
  };

  const handleCancel = () => {
    setEditingField(null);
    setEditValue("");
  };

  const handleSave = async (field) => {
    if (!editValue.trim()) {
      toast.error("Le champ ne peut pas être vide.");
      return;
    }
    setLoading(true);
    try {
      const payload = field === "name" ? { full_name: editValue } : { email: editValue };
      await api.updateMe(payload, token);
      await refreshUser();
      toast.success("Profil mis à jour avec succès.");
      setEditingField(null);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Erreur lors de la mise à jour.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Layout title="Votre profil utilisateur" breadcrumb="Profil">
      <div className="grid md:grid-cols-[1fr_1.4fr] gap-6">
        <Card>
          <div className="flex flex-col items-center text-center py-4">
            <span className="flex h-20 w-20 items-center justify-center rounded-full bg-primary text-white text-2xl font-bold">
              {user?.full_name?.[0]?.toUpperCase() || "?"}
            </span>
            <h3 className="mt-4 text-lg font-bold text-ink dark:text-white">{user?.full_name}</h3>
            <p className="text-sm text-muted">{user?.email}</p>
            <span className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-success-bg text-success-text px-3 py-1 text-xs font-bold">
              <CheckCircle2 size={13} /> Compte actif
            </span>
          </div>
        </Card>

        <Card title="Informations du compte">
          <dl className="divide-y divide-line dark:divide-darkline">
            
            {/* Nom complet */}
            <div className="flex items-center justify-between py-3.5 pt-0">
              <dt className="flex items-center gap-2.5 text-[13px] text-muted">
                <UserRound size={16} className="text-primary" /> Nom complet
              </dt>
              <dd className="text-[14px] font-semibold text-ink dark:text-white flex items-center gap-3">
                {editingField === "name" ? (
                  <div className="flex items-center gap-2">
                    <input
                      type="text"
                      value={editValue}
                      onChange={(e) => setEditValue(e.target.value)}
                      className="border border-line dark:border-darkline rounded px-2 py-1 text-sm bg-transparent outline-none focus:border-primary w-40"
                      autoFocus
                    />
                    <button onClick={() => handleSave("name")} disabled={loading} className="text-success-text hover:text-green-600 transition-colors">
                      <Save size={16} />
                    </button>
                    <button onClick={handleCancel} className="text-danger-text hover:text-red-600 transition-colors">
                      <X size={16} />
                    </button>
                  </div>
                ) : (
                  <>
                    {user?.full_name || "-"}
                    <button onClick={() => handleEditClick("name", user?.full_name)} className="text-muted hover:text-primary transition-colors" aria-label="Modifier le nom">
                      <Edit2 size={14} />
                    </button>
                  </>
                )}
              </dd>
            </div>

            {/* Adresse e-mail */}
            <div className="flex items-center justify-between py-3.5">
              <dt className="flex items-center gap-2.5 text-[13px] text-muted">
                <Mail size={16} className="text-primary" /> Adresse e-mail
              </dt>
              <dd className="text-[14px] font-semibold text-ink dark:text-white flex items-center gap-3">
                {editingField === "email" ? (
                  <div className="flex items-center gap-2">
                    <input
                      type="email"
                      value={editValue}
                      onChange={(e) => setEditValue(e.target.value)}
                      className="border border-line dark:border-darkline rounded px-2 py-1 text-sm bg-transparent outline-none focus:border-primary w-48"
                      autoFocus
                    />
                    <button onClick={() => handleSave("email")} disabled={loading} className="text-success-text hover:text-green-600 transition-colors">
                      <Save size={16} />
                    </button>
                    <button onClick={handleCancel} className="text-danger-text hover:text-red-600 transition-colors">
                      <X size={16} />
                    </button>
                  </div>
                ) : (
                  <>
                    {user?.email || "-"}
                    <button onClick={() => handleEditClick("email", user?.email)} className="text-muted hover:text-primary transition-colors" aria-label="Modifier l'email">
                      <Edit2 size={14} />
                    </button>
                  </>
                )}
              </dd>
            </div>
            
            {/* Rôle */}
            <div className="flex items-center justify-between py-3.5">
              <dt className="flex items-center gap-2.5 text-[13px] text-muted">
                <ShieldCheck size={16} className="text-primary" /> Rôle
              </dt>
              <dd className="text-[14px] font-semibold text-ink dark:text-white">
                {user?.role === "teacher" ? "Enseignant" : "Étudiant"}
              </dd>
            </div>

            {/* Date d'inscription */}
            <div className="flex items-center justify-between py-3.5">
              <dt className="flex items-center gap-2.5 text-[13px] text-muted">
                <CalendarDays size={16} className="text-primary" /> Date d'inscription
              </dt>
              <dd className="text-[14px] font-semibold text-ink dark:text-white">
                {user?.created_at ? user.created_at.slice(0, 10) : "-"}
              </dd>
            </div>

            {/* Consentement RGPD */}
            {user?.role === "student" && (
              <div className="flex items-center justify-between py-3.5 last:pb-0">
                <dt className="flex items-center gap-2.5 text-[13px] text-muted">
                  <ShieldCheck size={16} className="text-primary" /> Consentement RGPD
                </dt>
                <dd>
                  {user?.consent_given ? (
                    <span className="rounded-full bg-success-bg text-success-text px-2.5 py-1 text-xs font-bold">
                      Accordé
                    </span>
                  ) : (
                    <span className="rounded-full bg-danger-bg text-danger-text px-2.5 py-1 text-xs font-bold">
                      Non accordé
                    </span>
                  )}
                </dd>
              </div>
            )}
          </dl>
        </Card>
      </div>
    </Layout>
  );
}
