import { apiRequest } from "../lib/api";

function authHeaders(accessToken) {
  return {
    Authorization: `Bearer ${accessToken}`,
  };
}

export function fetchFunAtSchoolConfig(accessToken) {
  return apiRequest("/api/games/fun-at-school/config", {
    headers: authHeaders(accessToken),
  });
}

export function fetchFunAtSchoolLearning(accessToken, packId) {
  return apiRequest(`/api/games/fun-at-school/packs/${encodeURIComponent(packId)}/learn`, {
    headers: authHeaders(accessToken),
  });
}

export function createFunAtSchoolSession(accessToken, packId) {
  return apiRequest("/api/games/fun-at-school/sessions", {
    method: "POST",
    headers: authHeaders(accessToken),
    body: JSON.stringify({ pack_id: packId }),
  });
}

export function submitFunAtSchoolAnswer(accessToken, sessionId, answer) {
  return apiRequest(`/api/games/fun-at-school/sessions/${sessionId}/answer`, {
    method: "POST",
    headers: authHeaders(accessToken),
    body: JSON.stringify({ answer }),
  });
}

export function finishFunAtSchoolRound(accessToken, sessionId) {
  return apiRequest(`/api/games/fun-at-school/sessions/${sessionId}/finish`, {
    method: "POST",
    headers: authHeaders(accessToken),
  });
}
