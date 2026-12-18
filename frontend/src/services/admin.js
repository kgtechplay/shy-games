import { apiRequest } from "../lib/api";

function authHeaders(accessToken) {
  return {
    Authorization: `Bearer ${accessToken}`,
  };
}

export function fetchAdminDashboard(accessToken) {
  return apiRequest("/api/admin/dashboard", {
    headers: authHeaders(accessToken),
  });
}

export function updateAdminSettings(accessToken, payload) {
  return apiRequest("/api/admin/settings", {
    method: "PUT",
    headers: authHeaders(accessToken),
    body: JSON.stringify(payload),
  });
}

export function createAdminUser(accessToken, payload) {
  return apiRequest("/api/admin/users", {
    method: "POST",
    headers: authHeaders(accessToken),
    body: JSON.stringify(payload),
  });
}

export function updateAdminUserPassword(accessToken, loginId, password) {
  return apiRequest(`/api/admin/users/${encodeURIComponent(loginId)}/password`, {
    method: "PUT",
    headers: authHeaders(accessToken),
    body: JSON.stringify({ password }),
  });
}

export function approveAdminUser(accessToken, loginId) {
  return apiRequest(`/api/admin/users/${encodeURIComponent(loginId)}/approve`, {
    method: "POST",
    headers: authHeaders(accessToken),
  });
}

export function declineAdminUser(accessToken, loginId) {
  return apiRequest(`/api/admin/users/${encodeURIComponent(loginId)}/decline`, {
    method: "POST",
    headers: authHeaders(accessToken),
  });
}

// `payload` holds the text fields; `sourceFile` and `learningImages` are optional files.
export function generateFunAtSchoolPack(accessToken, payload, sourceFile, learningImages = []) {
  const form = new FormData();
  Object.entries(payload).forEach(([key, value]) => form.append(key, String(value ?? "")));
  if (sourceFile) {
    form.append("source_file", sourceFile);
  }
  learningImages.forEach((file) => form.append("learning_images", file));

  return apiRequest("/api/admin/fun-at-school/generate", {
    method: "POST",
    headers: authHeaders(accessToken),
    body: form,
  });
}

export function setFunAtSchoolPackStatus(accessToken, packId, status) {
  return apiRequest(`/api/admin/fun-at-school/packs/${encodeURIComponent(packId)}/status`, {
    method: "PUT",
    headers: authHeaders(accessToken),
    body: JSON.stringify({ status }),
  });
}
