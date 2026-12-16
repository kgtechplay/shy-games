const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

function describeError(detail) {
  if (typeof detail === "string" && detail) {
    return detail;
  }

  // FastAPI validation errors arrive as a list of { loc, msg } objects.
  if (Array.isArray(detail) && detail.length) {
    return detail
      .map((item) => {
        const field = Array.isArray(item.loc) ? item.loc[item.loc.length - 1] : "";
        return field ? `${field}: ${item.msg}` : item.msg;
      })
      .join(" ");
  }

  return "Something went wrong while talking to the server.";
}

export async function apiRequest(path, options = {}) {
  const { headers: customHeaders = {}, ...restOptions } = options;

  // For FormData (file uploads) the browser must set the multipart Content-Type and boundary itself.
  const isFormData = restOptions.body instanceof FormData;

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...restOptions,
    headers: {
      ...(isFormData ? {} : { "Content-Type": "application/json" }),
      ...customHeaders,
    },
  });

  const isJson = response.headers.get("content-type")?.includes("application/json");
  const payload = isJson ? await response.json() : null;

  if (!response.ok) {
    throw new Error(describeError(payload?.detail));
  }

  return payload;
}
