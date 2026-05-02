import { apiRequest } from "../lib/api";

export function fetchStoryConfig(accessToken) {
  return apiRequest("/api/games/story/config", {
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  });
}

export function createStorySession(accessToken, payload) {
  return apiRequest("/api/games/story/sessions", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify(payload),
  });
}

export function startStoryQuiz(accessToken, sessionId) {
  return apiRequest(`/api/games/story/sessions/${sessionId}/start-quiz`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  });
}

export function answerStoryQuestion(accessToken, sessionId, optionId) {
  return apiRequest(`/api/games/story/sessions/${sessionId}/answer`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ option_id: optionId }),
  });
}
