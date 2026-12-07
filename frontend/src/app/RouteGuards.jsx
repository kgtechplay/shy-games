import { Navigate } from "react-router-dom";
import { useAuth } from "./AuthContext";

function homePathForUser(user) {
  return user?.role === "admin" ? "/admin" : "/hub";
}

export function ProtectedRoute({ children }) {
  const { isAuthenticated } = useAuth();
  if (!isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  return children;
}

export function AdminRoute({ children }) {
  const { isAuthenticated, session } = useAuth();
  if (!isAuthenticated) {
    return <Navigate to="/" replace />;
  }
  if (session?.user?.role !== "admin") {
    return <Navigate to="/hub" replace />;
  }
  return children;
}

export function PublicOnlyRoute({ children }) {
  const { isAuthenticated, session } = useAuth();
  if (isAuthenticated) {
    return <Navigate to={homePathForUser(session?.user)} replace />;
  }

  return children;
}
