import { apiRequest } from "../lib/api";

export function fetchPuzzlesConfig(accessToken) {
  return apiRequest("/api/games/puzzles/config", {
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  });
}

export function createPuzzleSession(accessToken, difficulty) {
  return apiRequest("/api/games/puzzles/sessions", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ difficulty }),
  });
}

export function submitPuzzleAnswer(accessToken, sessionId, optionId) {
  return apiRequest(`/api/games/puzzles/sessions/${sessionId}/answer`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ option_id: optionId }),
  });
}

export function nextPuzzle(accessToken, sessionId, difficulty) {
  return apiRequest(`/api/games/puzzles/sessions/${sessionId}/next`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ difficulty }),
  });
}
