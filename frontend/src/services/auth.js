import { apiRequest } from "../lib/api";

export function login({ loginId, password }) {
  return apiRequest("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({
      login_id: loginId,
      password,
    }),
  });
}

export function signup({ loginId, email, password }) {
  return apiRequest("/api/auth/signup", {
    method: "POST",
    body: JSON.stringify({
      login_id: loginId,
      email,
      password,
    }),
  });
}

export function fetchSupportContact() {
  return apiRequest("/api/auth/support");
}

export function deleteAccount({ loginId, password }) {
  return apiRequest("/api/auth/delete-account", {
    method: "POST",
    body: JSON.stringify({
      login_id: loginId,
      password,
    }),
  });
}

export function requestPasswordReset(identifier) {
  return apiRequest("/api/auth/forgot-password", {
    method: "POST",
    body: JSON.stringify({ identifier }),
  });
}

export function changePassword(accessToken, { currentPassword, newPassword }) {
  return apiRequest("/api/auth/change-password", {
    method: "POST",
    headers: { Authorization: `Bearer ${accessToken}` },
    body: JSON.stringify({
      current_password: currentPassword,
      new_password: newPassword,
    }),
  });
}
