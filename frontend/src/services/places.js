import { apiRequest } from "../lib/api";

export function fetchPlacesConfig(accessToken) {
  return apiRequest("/api/games/places/config", {
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  });
}

export function createPlacesSession(accessToken, difficulty) {
  return apiRequest("/api/games/places/sessions", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ difficulty }),
  });
}

export function submitPlacesAnswer(accessToken, sessionId, optionId) {
  return apiRequest(`/api/games/places/sessions/${sessionId}/answer`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ option_id: optionId }),
  });
}

export function nextPlacesQuestion(accessToken, sessionId, difficulty) {
  return apiRequest(`/api/games/places/sessions/${sessionId}/next`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ difficulty }),
  });
}
