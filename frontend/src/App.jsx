import NotificationsPage from "./pages/NotificationsPage";
import ClaimsPage from "./pages/ClaimsPage";
import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./context/AuthContext";
import AuthPage from "./pages/AuthPage";
import ProfilePage from "./pages/ProfilePage";
import TeacherDashboard from "./pages/TeacherDashboard";
import ClassesPage from "./pages/ClassesPage";
import AdminDashboard from "./pages/AdminDashboard";
import StudentSpace from "./pages/StudentSpace";
import StudentSessionView from "./pages/StudentSessionView";
import StudentCoursePage from "./pages/StudentCoursePage";
import SettingsPage from "./pages/SettingsPage";
import RecommendationsPage from "./pages/RecommendationsPage";
import TeacherCoursePage from "./pages/TeacherCoursePage";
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
  const allowedRoles = Array.isArray(role) ? role : [role];
  return allowedRoles.includes(user?.role) ? children : <Navigate to="/profil" replace />;
}

function RoleHomeRedirect() {
  const { user } = useAuth();
  if (user?.role === "admin") return <Navigate to="/admin" replace />;
  if (user?.role === "teacher") return <Navigate to="/tableau-de-bord" replace />;
  return <Navigate to="/espace-etudiant" replace />;
}

export default function App() {
  const { isAuthenticated, loading } = useAuth();

  if (loading) return <Splash />;

  return (
    <Routes>
      <Route
        path="/connexion"
        element={isAuthenticated ? <RoleHomeRedirect /> : <AuthPage />}
      />

      <Route
        path="/reset-password"
        element={isAuthenticated ? <RoleHomeRedirect /> : <AuthPage isReset />}
      />

      <Route
        path="/notifications"
        element={
          <RequireAuth>
            <NotificationsPage />
          </RequireAuth>
        }
      />

      <Route
        path="/reclamations"
        element={
          <RequireAuth>
            <ClaimsPage />
          </RequireAuth>
        }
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
        path="/admin"
        element={
          <RequireAuth>
            <RequireRole role="admin">
              <AdminDashboard />
            </RequireRole>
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
        path="/classes"
        element={
          <RequireAuth>
            <RequireRole role={["teacher", "admin"]}>
              <ClassesPage />
            </RequireRole>
          </RequireAuth>
        }
      />

      <Route
        path="/enseignant/cours/:courseId"
        element={
          <RequireAuth>
            <RequireRole role="teacher">
              <TeacherCoursePage />
            </RequireRole>
          </RequireAuth>
        }
      />

      <Route
        path="/seances"
        element={<Navigate to="/tableau-de-bord" replace />}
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
        path="/etudiant/cours/:courseId"
        element={
          <RequireAuth>
            <RequireRole role="student">
              <StudentCoursePage />
            </RequireRole>
          </RequireAuth>
        }
      />

      <Route
        path="/etudiant/seances/:sessionId"
        element={
          <RequireAuth>
            <RequireRole role="student">
              <StudentSessionView />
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

      <Route path="*" element={isAuthenticated ? <RoleHomeRedirect /> : <Navigate to="/connexion" replace />} />
    </Routes>
  );
}
