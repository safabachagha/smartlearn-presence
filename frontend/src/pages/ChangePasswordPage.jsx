import { useState } from "react";
import { Eye, EyeOff } from "lucide-react";
import Layout from "../components/Layout";
import Card from "../components/Card";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { api, ApiError } from "../lib/api";

export default function ChangePasswordPage() {
  const { token } = useAuth();
  const toast = useToast();

  const [oldPassword, setOldPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [showOld, setShowOld] = useState(false);
  const [showNew, setShowNew] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);

  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!oldPassword || !newPassword || !confirmPassword) {
      toast.error("Veuillez remplir tous les champs.");
      return;
    }

    if (newPassword.length < 6) {
      toast.error("Le nouveau mot de passe doit contenir au moins 6 caractères.");
      return;
    }

    if (newPassword !== confirmPassword) {
      toast.error("Le nouveau mot de passe et la confirmation ne correspondent pas.");
      return;
    }

    setLoading(true);
    try {
      await api.changePassword(oldPassword, newPassword, token);
      toast.success("Mot de passe modifié avec succès !");
      setOldPassword("");
      setNewPassword("");
      setConfirmPassword("");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erreur lors de la modification du mot de passe.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Layout title="Changer le mot de passe" breadcrumb="Changer le mot de passe">
      <div className="max-w-2xl mx-auto py-4">
        <Card>
          <form onSubmit={handleSubmit} className="space-y-6 py-2">

            {/* Old Password */}
            <div className="relative">
              <input
                type={showOld ? "text" : "password"}
                placeholder="Old Password"
                value={oldPassword}
                onChange={(e) => setOldPassword(e.target.value)}
                className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-darksurface px-4 py-3.5 pr-12 text-[14px] text-ink dark:text-white placeholder:text-slate-400 focus:border-primary focus:outline-none transition-colors shadow-sm"
              />
              <button
                type="button"
                onClick={() => setShowOld((v) => !v)}
                className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition-colors"
                aria-label={showOld ? "Masquer le mot de passe" : "Afficher le mot de passe"}
              >
                {showOld ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>

            {/* New Password */}
            <div className="relative">
              <input
                type={showNew ? "text" : "password"}
                placeholder="New Password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-darksurface px-4 py-3.5 pr-12 text-[14px] text-ink dark:text-white placeholder:text-slate-400 focus:border-primary focus:outline-none transition-colors shadow-sm"
              />
              <button
                type="button"
                onClick={() => setShowNew((v) => !v)}
                className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition-colors"
                aria-label={showNew ? "Masquer le mot de passe" : "Afficher le mot de passe"}
              >
                {showNew ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>

            {/* Confirm New Password */}
            <div className="relative">
              <input
                type={showConfirm ? "text" : "password"}
                placeholder="Confirm New Password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-darksurface px-4 py-3.5 pr-12 text-[14px] text-ink dark:text-white placeholder:text-slate-400 focus:border-primary focus:outline-none transition-colors shadow-sm"
              />
              <button
                type="button"
                onClick={() => setShowConfirm((v) => !v)}
                className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition-colors"
                aria-label={showConfirm ? "Masquer le mot de passe" : "Afficher le mot de passe"}
              >
                {showConfirm ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>

            {/* Submit Button */}
            <div className="flex justify-end pt-2">
              <button
                type="submit"
                disabled={loading}
                className="rounded-xl bg-[#0f172a] dark:bg-slate-800 hover:bg-[#1e293b] dark:hover:bg-slate-700 text-white font-semibold text-[14px] px-6 py-3 transition-all duration-150 shadow-md disabled:opacity-60"
              >
                {loading ? "Enregistrement…" : "Save Changes"}
              </button>
            </div>

          </form>
        </Card>
      </div>
    </Layout>
  );
}
