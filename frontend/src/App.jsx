import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./context/AuthContext";
import AuthPage from "./pages/AuthPage";
import ProfilePage from "./pages/ProfilePage";
import TeacherDashboard from "./pages/TeacherDashboard";
import SessionsPage from "./pages/SessionsPage";
import StudentSpace from "./pages/StudentSpace";
import SettingsPage from "./pages/SettingsPage";
import EngagementPage from "./pages/EngagementPage";
import RecommendationsPage from "./pages/RecommendationsPage";
import ChangePasswordPage from "./pages/ChangePasswordPage";

function Splash() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-white dark:bg-darkbg">
      <div className="flex flex-col items-center gap-3">
        <span className="h-9 w-9 rounded-full border-2 border-primary border-t-transparent animate-spin" />
        <p className="text-[13px] text-muted">Chargement de SmartLearn Presence…</p>
      </div>
    </div>
  );
}

function RequireAuth({ children }) {
  const { isAuthenticated, loading } = useAuth();
  if (loading) return <Splash />;
  return isAuthenticated ? children : <Navigate to="/connexion" replace />;
}

function RequireRole({ role, children }) {
  const { user } = useAuth();
  return user?.role === role ? children : <Navigate to="/profil" replace />;
}

export default function App() {
  const { isAuthenticated, loading } = useAuth();

  if (loading) return <Splash />;

  return (
    <Routes>
      <Route
        path="/connexion"
        element={isAuthenticated ? <Navigate to="/profil" replace /> : <AuthPage />}
      />

      <Route
        path="/reset-password"
        element={isAuthenticated ? <Navigate to="/profil" replace /> : <AuthPage isReset />}
      />

      <Route
        path="/profil"
        element={
          <RequireAuth>
            <ProfilePage />
          </RequireAuth>
        }
      />

      <Route
        path="/changer-mot-de-passe"
        element={
          <RequireAuth>
            <ChangePasswordPage />
          </RequireAuth>
        }
      />

      <Route
        path="/engagement"
        element={
          <RequireAuth>
            <EngagementPage />
          </RequireAuth>
        }
      />

      <Route
        path="/tableau-de-bord"
        element={
          <RequireAuth>
            <RequireRole role="teacher">
              <TeacherDashboard />
            </RequireRole>
          </RequireAuth>
        }
      />

      <Route
        path="/seances"
        element={
          <RequireAuth>
            <RequireRole role="teacher">
              <SessionsPage />
            </RequireRole>
          </RequireAuth>
        }
      />

      <Route
        path="/configuration"
        element={
          <RequireAuth>
            <RequireRole role="teacher">
              <SettingsPage />
            </RequireRole>
          </RequireAuth>
        }
      />

      <Route
        path="/espace-etudiant"
        element={
          <RequireAuth>
            <RequireRole role="student">
              <StudentSpace />
            </RequireRole>
          </RequireAuth>
        }
      />

      <Route
        path="/recommandations"
        element={
          <RequireAuth>
            <RequireRole role="student">
              <RecommendationsPage />
            </RequireRole>
          </RequireAuth>
        }
      />

      <Route path="*" element={<Navigate to={isAuthenticated ? "/profil" : "/connexion"} replace />} />
    </Routes>
  );
}
