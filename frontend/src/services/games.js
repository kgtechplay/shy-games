import { apiRequest } from "../lib/api";

export function fetchGames(accessToken) {
  return apiRequest("/api/games", {
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  });
}
