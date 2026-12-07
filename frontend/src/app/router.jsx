import { createBrowserRouter } from "react-router-dom";
import { AdminRoute, ProtectedRoute, PublicOnlyRoute } from "./RouteGuards";
import { LoginPage } from "../features/auth/pages/LoginPage";
import { HubPage } from "../features/hub/pages/HubPage";
import { AdminPage } from "../features/admin/pages/AdminPage";
import { FunAtSchoolPage } from "../features/games/modules/fun-at-school/pages/FunAtSchoolPage";
import { QuizzoPage } from "../features/games/modules/quizzo/pages/QuizzoPage";
import { PuzzlesPage } from "../features/games/modules/puzzles/pages/PuzzlesPage";
import { PlacesPage } from "../features/games/modules/places/pages/PlacesPage";
import { RiddlesPage } from "../features/games/modules/riddles/pages/RiddlesPage";
import { MathsPage } from "../features/games/modules/maths/pages/MathsPage";
import { StoryPage } from "../features/games/modules/read-a-story/pages/StoryPage";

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
