import { createBrowserRouter } from "react-router-dom";
import { AdminRoute, ProtectedRoute, PublicOnlyRoute } from "./RouteGuards";
import { LoginPage } from "../features/auth/pages/LoginPage";
import { SignupPage } from "../features/auth/pages/SignupPage";
import { ForgotPasswordPage } from "../features/auth/pages/ForgotPasswordPage";
import { ChangePasswordPage } from "../features/auth/pages/ChangePasswordPage";
import { HubPage } from "../features/hub/pages/HubPage";
import { AdminPage } from "../features/admin/pages/AdminPage";
import { FunAtSchoolPage } from "../features/games/modules/fun-at-school/pages/FunAtSchoolPage";
import { QuizzoPage } from "../features/games/modules/quizzo/pages/QuizzoPage";
import { PuzzlesPage } from "../features/games/modules/puzzles/pages/PuzzlesPage";
import { PlacesPage } from "../features/games/modules/places/pages/PlacesPage";
import { RiddlesPage } from "../features/games/modules/riddles/pages/RiddlesPage";
import { MathsPage } from "../features/games/modules/maths/pages/MathsPage";
import { StoryPage } from "../features/games/modules/read-a-story/pages/StoryPage";
import { DeleteAccountPage } from "../features/legal/pages/DeleteAccountPage";
import { ChildPolicyPage } from "../features/legal/pages/ChildPolicyPage";
import { PrivacyPolicyPage } from "../features/legal/pages/PrivacyPolicyPage";
import { TermsPage } from "../features/legal/pages/TermsPage";

export const router = createBrowserRouter([
  {
    path: "/",
    element: (
      <PublicOnlyRoute>
        <LoginPage />
      </PublicOnlyRoute>
    ),
  },
  {
    path: "/signup",
    element: (
      <PublicOnlyRoute>
        <SignupPage />
      </PublicOnlyRoute>
    ),
  },
  {
    path: "/delete-account",
    element: <DeleteAccountPage />,
  },
  {
    path: "/child-policy",
    element: <ChildPolicyPage />,
  },
  {
    path: "/privacy",
    element: <PrivacyPolicyPage />,
  },
  {
    path: "/terms",
    element: <TermsPage />,
  },
  {
    path: "/forgot-password",
    element: (
      <PublicOnlyRoute>
        <ForgotPasswordPage />
      </PublicOnlyRoute>
    ),
  },
  {
    path: "/change-password",
    element: (
      <ProtectedRoute>
        <ChangePasswordPage />
      </ProtectedRoute>
    ),
  },
  {
    path: "/hub",
    element: (
      <ProtectedRoute>
        <HubPage />
      </ProtectedRoute>
    ),
  },
  {
    path: "/admin",
    element: (
      <AdminRoute>
        <AdminPage />
      </AdminRoute>
    ),
  },
  {
    path: "/games/fun-at-school",
    element: (
      <ProtectedRoute>
        <FunAtSchoolPage />
      </ProtectedRoute>
    ),
  },
  {
    path: "/games/quizzo",
    element: (
      <ProtectedRoute>
        <QuizzoPage />
      </ProtectedRoute>
    ),
  },
  {
    path: "/games/puzzles",
    element: (
      <ProtectedRoute>
        <PuzzlesPage />
      </ProtectedRoute>
    ),
  },
  {
    path: "/games/places",
    element: (
      <ProtectedRoute>
        <PlacesPage />
      </ProtectedRoute>
    ),
  },
  {
    path: "/games/riddles",
    element: (
      <ProtectedRoute>
        <RiddlesPage />
      </ProtectedRoute>
    ),
  },
  {
    path: "/games/maths",
    element: (
      <ProtectedRoute>
        <MathsPage />
      </ProtectedRoute>
    ),
  },
  {
    path: "/games/read-a-story",
    element: (
      <ProtectedRoute>
        <StoryPage />
      </ProtectedRoute>
    ),
  },
]);
