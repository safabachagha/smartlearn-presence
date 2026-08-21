import { useState, useRef } from "react";
import { CheckCircle2, Mail, ShieldCheck, UserRound, CalendarDays, Edit2, X, Save, Camera, Trash2, Loader2 } from "lucide-react";
import Layout from "../components/Layout";
import Card from "../components/Card";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { api, getBackendHost } from "../lib/api";

export default function ProfilePage() {
  const { user, refreshUser, token } = useAuth();
  const toast = useToast();
  const fileInputRef = useRef(null);
  
  const [editingField, setEditingField] = useState(null); // 'name', 'email', or null
  const [editValue, setEditValue] = useState("");
  const [loading, setLoading] = useState(false);
  const [uploadingAvatar, setUploadingAvatar] = useState(false);
  const [deletingAvatar, setDeletingAvatar] = useState(false);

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

  const handleAvatarFileSelect = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingAvatar(true);
    try {
      await api.uploadAvatar(file, token);
      await refreshUser();
      toast.success("Photo de profil mise à jour avec succès !");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Échec du téléversement de la photo.");
    } finally {
      setUploadingAvatar(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleAvatarDelete = async () => {
    if (!window.confirm("Voulez-vous vraiment supprimer votre photo de profil ?")) return;
    setDeletingAvatar(true);
    try {
      await api.deleteAvatar(token);
      await refreshUser();
      toast.success("Photo de profil supprimée.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Échec de la suppression.");
    } finally {
      setDeletingAvatar(false);
    }
  };

  return (
    <Layout title="Votre profil utilisateur" breadcrumb="Profil">
      <div className="grid md:grid-cols-[1fr_1.4fr] gap-6">
        <Card>
          <div className="flex flex-col items-center text-center py-4">
            {/* Input fichier caché pour l'upload d'avatar */}
            <input
              type="file"
              ref={fileInputRef}
              onChange={handleAvatarFileSelect}
              accept="image/jpeg,image/png,image/webp,image/gif"
              className="hidden"
            />

            <div className="relative group">
              {user?.photo_url ? (
                <img
                  src={`${getBackendHost()}${user.photo_url}`}
                  alt="Photo de profil"
                  className="h-24 w-24 rounded-full object-cover border-2 border-line shadow-sm"
                />
              ) : (
                <span className="flex h-24 w-24 items-center justify-center rounded-full bg-primary text-white text-3xl font-bold">
                  {user?.full_name?.[0]?.toUpperCase() || "?"}
                </span>
              )}

              {/* Overlay / Bouton pour modifier la photo */}
              <button
                onClick={() => fileInputRef.current?.click()}
                disabled={uploadingAvatar || deletingAvatar}
                className="absolute bottom-0 right-0 p-2 bg-primary text-white rounded-full shadow-md hover:bg-primary-dark transition-colors focus:outline-none disabled:opacity-50"
                title="Modifier la photo de profil"
              >
                {uploadingAvatar ? <Loader2 size={16} className="animate-spin" /> : <Camera size={16} />}
              </button>
            </div>

            {/* Actions sur la photo */}
            <div className="mt-3 flex items-center gap-2">
              <button
                onClick={() => fileInputRef.current?.click()}
                disabled={uploadingAvatar || deletingAvatar}
                className="text-[12px] font-semibold text-primary hover:underline"
              >
                {user?.photo_url ? "Changer de photo" : "Ajouter une photo"}
              </button>
              {user?.photo_url && (
                <>
                  <span className="text-muted text-[12px]">•</span>
                  <button
                    onClick={handleAvatarDelete}
                    disabled={uploadingAvatar || deletingAvatar}
                    className="text-[12px] font-semibold text-danger-text hover:underline flex items-center gap-1"
                  >
                    <Trash2 size={12} /> Supprimer
                  </button>
                </>
              )}
            </div>

            <h3 className="mt-3 text-lg font-bold text-ink dark:text-white">{user?.full_name}</h3>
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
                      className="border border-line dark:border-darkline rounded px-2 py-1 text-sm bg-transparent outline-none focus:border-primary w-full max-w-[160px]"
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
                      className="border border-line dark:border-darkline rounded px-2 py-1 text-sm bg-transparent outline-none focus:border-primary w-full max-w-[192px]"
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
