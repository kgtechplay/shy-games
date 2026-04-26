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
