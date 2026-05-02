import { apiRequest } from "../lib/api";

export function fetchRiddlesConfig(accessToken) {
  return apiRequest("/api/games/riddles/config", {
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  });
}

export function createRiddleSession(accessToken, difficulty) {
  return apiRequest("/api/games/riddles/sessions", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ difficulty }),
  });
}

export function submitRiddleAnswer(accessToken, sessionId, optionId) {
  return apiRequest(`/api/games/riddles/sessions/${sessionId}/answer`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ option_id: optionId }),
  });
}

export function nextRiddle(accessToken, sessionId, difficulty) {
  return apiRequest(`/api/games/riddles/sessions/${sessionId}/next`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ difficulty }),
  });
}
