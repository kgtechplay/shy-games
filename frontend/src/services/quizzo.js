import { apiRequest } from "../lib/api";

export function fetchQuizzoConfig(accessToken) {
  return apiRequest("/api/games/quizzo/config", {
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  });
}

export function createQuizzoSession(accessToken, payload) {
  return apiRequest("/api/games/quizzo/sessions", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify(payload),
  });
}

export function answerQuizzoQuestion(accessToken, sessionId, optionId) {
  return apiRequest(`/api/games/quizzo/sessions/${sessionId}/answer`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ option_id: optionId }),
  });
}
