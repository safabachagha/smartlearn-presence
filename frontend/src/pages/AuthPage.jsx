import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Eye, EyeOff, KeyRound, Mail, User } from "lucide-react";
import ReCAPTCHA from "react-google-recaptcha";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { api, ApiError } from "../lib/api";
import espritLogo from "../assets/esprit-logo.png";
import aiIllustration from "../assets/ai-illustration.png";

export default function AuthPage({ isReset }) {
  const [tab, setTab] = useState(isReset ? "reset_password" : "login");

  return (
    <div className="min-h-screen grid lg:grid-cols-[1.1fr_1fr] bg-white">
      {/* ==================== COLONNE GAUCHE (grisée) ==================== */}
      <div className="hidden lg:flex flex-col justify-start pt-1 pb-12 px-16 bg-neutral-50 border-r border-line">
        <img
          src={espritLogo}
          alt="ESPRIT — Se former autrement"
          className="h-20 w-auto max-w-[170px] object-contain mb-5 -ml-6"
        />

        <p className="text-[13px] font-bold uppercase tracking-[0.14em] text-primary mb-3">
          Connectez-vous à votre espace
        </p>
        <h1 className="text-[38px] font-extrabold text-ink leading-[1.15]">
          SmartLearn <span className="text-primary">Presence</span>
        </h1>
        <div className="h-1 w-14 bg-primary rounded-full mt-5 mb-8" />

        <img
          src={aiIllustration}
          alt="Reconnaissance faciale et tableau de bord d'engagement en temps réel"
          className="w-full max-w-[430px] h-[250px] object-cover rounded-2xl border border-line shadow-card"
        />
      </div>

      {/* ==================== COLONNE DROITE ==================== */}
      <div className="flex flex-col justify-start pt-10 px-6 sm:px-14 pb-14 bg-sidebar/30 lg:bg-white">
        <div className="mx-auto w-full max-w-[400px]">
          {/* Version mobile */}
          <div className="lg:hidden text-center mb-9">
            <img
              src={espritLogo}
              alt="ESPRIT — Se former autrement"
              className="mx-auto h-14 w-auto max-w-[220px] object-contain mb-4"
            />
            <p className="text-[11px] font-bold uppercase tracking-[0.14em] text-primary mb-1.5">
              Connectez-vous à votre espace
            </p>
            <h2 className="text-2xl font-extrabold text-ink leading-tight">
              SmartLearn <span className="text-primary">Presence</span>
            </h2>
          </div>

          {tab === "login" || tab === "register" ? (
            <div className="flex rounded-lg border border-line bg-sidebar p-1 mb-8">
              {[
                ["login", "Se connecter"],
                ["register", "S'inscrire"],
              ].map(([key, label]) => (
                <button
                  key={key}
                  onClick={() => setTab(key)}
                  className={`flex-1 rounded-md py-2.5 text-sm font-bold transition-colors ${
                    tab === key ? "bg-white text-primary shadow-card" : "text-muted"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          ) : null}

          {tab === "login" && <LoginForm onForgot={() => setTab("forgot_password")} />}
          {tab === "register" && <RegisterForm onDone={() => setTab("login")} />}
          {tab === "forgot_password" && <ForgotPasswordForm onBack={() => setTab("login")} />}
          {tab === "reset_password" && <ResetPasswordForm onDone={() => setTab("login")} />}
        </div>
      </div>
    </div>
  );
}

function Field({ icon: Icon, ...props }) {
  return (
    <div className="relative">
      <Icon size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-muted" />
      <input
        {...props}
        className="w-full rounded-lg border border-line bg-white pl-10 pr-4 py-3 text-[14px] placeholder:text-muted/70 focus:border-primary transition-colors"
      />
    </div>
  );
}

function PasswordField({ value, onChange, placeholder = "••••••••", autoComplete }) {
  const [show, setShow] = useState(false);
  return (
    <div className="relative">
      <Field
        icon={KeyRound}
        type={show ? "text" : "password"}
        placeholder={placeholder}
        value={value}
        onChange={onChange}
        autoComplete={autoComplete}
      />
      <button
        type="button"
        onClick={() => setShow((v) => !v)}
        className="absolute right-3.5 top-1/2 -translate-y-1/2 text-muted"
        aria-label={show ? "Masquer le mot de passe" : "Afficher le mot de passe"}
      >
        {show ? <EyeOff size={16} /> : <Eye size={16} />}
      </button>
    </div>
  );
}

function LoginForm({ onForgot }) {
  const { login } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [captcha, setCaptcha] = useState(null);
  const [loading, setLoading] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    if (!email || !password || !captcha) {
      toast.error("Veuillez remplir tous les champs et valider le Captcha.");
      return;
    }
    setLoading(true);
    try {
      const me = await login(email, password);
      toast.success("Connexion réussie !");
      // Redirection selon le rôle
      if (me?.role === "admin") {
        navigate("/admin");
      } else if (me?.role === "teacher") {
        navigate("/tableau-de-bord");
      } else {
        navigate("/espace-etudiant");
      }
    } catch (err) {
      toast.error(err instanceof ApiError ? `Erreur : ${err.message}` : "Échec de connexion.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={submit} className="space-y-4">
      <p className="text-[14px] text-muted mb-2">
        Veuillez entrer vos identifiants pour accéder à votre espace.
      </p>
      <Field
        icon={Mail}
        type="email"
        placeholder="exemple@esprit.tn"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        autoComplete="username"
      />
      <div>
        <PasswordField value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" />
        <div className="flex justify-end mt-1.5">
          <button
            type="button"
            onClick={onForgot}
            className="text-[12px] font-semibold text-primary hover:underline"
          >
            Mot de passe oublié ?
          </button>
        </div>
      </div>

      <div className="flex justify-center scale-[0.85] transform origin-center">
        <ReCAPTCHA
          sitekey="6LeIxAcTAAAAAJcZVRqyHh71UMIEGNQ_MXjiZKhI"
          onChange={(val) => setCaptcha(val)}
        />
      </div>

      <button
        type="submit"
        disabled={loading}
        className="w-full rounded-lg bg-primary py-3 text-[15px] font-bold text-white hover:bg-primary-dark hover:shadow-pop transition-all disabled:opacity-60"
      >
        {loading ? "Connexion en cours…" : "Se connecter"}
      </button>
    </form>
  );
}

function RegisterForm({ onDone }) {
  const { register } = useAuth();
  const toast = useToast();
  const [form, setForm] = useState({ full_name: "", email: "", password: "", role: "student" });
  const [captcha, setCaptcha] = useState(null);
  const [loading, setLoading] = useState(false);

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  const submit = async (e) => {
    e.preventDefault();
    if (!form.full_name || !form.email || !form.password || !captcha) {
      toast.error("Veuillez remplir tous les champs et valider le Captcha.");
      return;
    }
    setLoading(true);
    try {
      await register(form);
      toast.success("Compte créé avec succès ! Vous pouvez maintenant vous connecter.");
      onDone();
    } catch (err) {
      toast.error(err instanceof ApiError ? `Erreur : ${err.message}` : "Échec de l'inscription.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={submit} className="space-y-4">
      <p className="text-[14px] text-muted mb-2">Créez votre compte SmartLearn Presence.</p>
      <Field icon={User} placeholder="Nom & prénom" value={form.full_name} onChange={set("full_name")} />
      <Field icon={Mail} type="email" placeholder="exemple@esprit.tn" value={form.email} onChange={set("email")} />
      <PasswordField value={form.password} onChange={set("password")} autoComplete="new-password" />

      <div className="flex rounded-lg border border-line p-1 bg-sidebar">
        {[
          ["student", "Étudiant"],
          ["teacher", "Enseignant"],
        ].map(([value, label]) => (
          <button
            type="button"
            key={value}
            onClick={() => setForm((f) => ({ ...f, role: value }))}
            className={`flex-1 rounded-md py-2 text-sm font-semibold transition-colors ${
              form.role === value ? "bg-white shadow-card text-primary" : "text-muted"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="flex justify-center scale-[0.85] transform origin-center">
        <ReCAPTCHA
          sitekey="6LeIxAcTAAAAAJcZVRqyHh71UMIEGNQ_MXjiZKhI"
          onChange={(val) => setCaptcha(val)}
        />
      </div>

      <button
        type="submit"
        disabled={loading}
        className="w-full rounded-lg bg-primary py-3 text-[15px] font-bold text-white hover:bg-primary-dark hover:shadow-pop transition-all disabled:opacity-60"
      >
        {loading ? "Création en cours…" : "Créer mon compte"}
      </button>
    </form>
  );
}

function ForgotPasswordForm({ onBack }) {
  const toast = useToast();
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    if (!email) {
      toast.error("Veuillez entrer votre adresse e-mail.");
      return;
    }
    setLoading(true);
    try {
      await api.forgotPassword(email);
      // Le backend ne retourne plus dev_reset_link dans la réponse (sécurité corrigée)
      // Le token est loggué côté serveur uniquement si SMTP n'est pas configuré
      toast.success("Si cette adresse existe, un lien de réinitialisation a été envoyé.");
      onBack();
    } catch (err) {
      toast.error("Une erreur est survenue.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={submit} className="space-y-4">
      <h3 className="text-xl font-bold text-ink">Mot de passe oublié</h3>
      <p className="text-[14px] text-muted mb-2">
        Entrez votre adresse email et nous vous enverrons un lien pour réinitialiser votre mot de passe.
      </p>
      <Field
        icon={Mail}
        type="email"
        placeholder="exemple@esprit.tn"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
      />
      <button
        type="submit"
        disabled={loading}
        className="w-full rounded-lg bg-primary py-3 text-[15px] font-bold text-white hover:bg-primary-dark transition-all disabled:opacity-60"
      >
        {loading ? "Envoi en cours…" : "Envoyer le lien"}
      </button>
      <button
        type="button"
        onClick={onBack}
        className="w-full text-sm font-semibold text-muted hover:text-ink mt-2"
      >
        Retour à la connexion
      </button>
    </form>
  );
}

function ResetPasswordForm({ onDone }) {
  const toast = useToast();
  const navigate = useNavigate();
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const token = new URLSearchParams(window.location.search).get("token");

  const submit = async (e) => {
    e.preventDefault();
    if (!password) {
      toast.error("Veuillez entrer un nouveau mot de passe.");
      return;
    }
    setLoading(true);
    try {
      await api.resetPassword(token, password);
      toast.success("Mot de passe modifié avec succès ! Vous pouvez vous connecter.");
      navigate("/connexion");
      onDone();
    } catch (err) {
      toast.error("Le lien est invalide ou a expiré.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={submit} className="space-y-4">
      <h3 className="text-xl font-bold text-ink">Nouveau mot de passe</h3>
      <p className="text-[14px] text-muted mb-2">Veuillez définir votre nouveau mot de passe.</p>
      <PasswordField value={password} onChange={(e) => setPassword(e.target.value)} />
      <button
        type="submit"
        disabled={loading}
        className="w-full rounded-lg bg-primary py-3 text-[15px] font-bold text-white hover:bg-primary-dark transition-all disabled:opacity-60"
      >
        {loading ? "Mise à jour en cours…" : "Mettre à jour mon mot de passe"}
      </button>
      <button
        type="button"
        onClick={() => {
          navigate("/connexion");
          onDone();
        }}
        className="w-full text-sm font-semibold text-muted hover:text-ink mt-2"
      >
        Retour à la connexion
      </button>
    </form>
  );
}