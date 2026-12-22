const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

export function getStoredToken() {
  return localStorage.getItem("nexora_token");
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem("nexora_token", token);
  } else {
    localStorage.removeItem("nexora_token");
  }
}

export async function apiRequest(endpoint, options = {}) {
  const token = getStoredToken();
  const isFormData = options.body instanceof FormData;

  const headers = {
    ...(isFormData ? {} : { "Content-Type": "application/json" }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers,
  };

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (response.status === 204) return null;

  const payload = await response.json().catch(() => null);

  if (!response.ok) {
    const firstDetail = Array.isArray(payload?.error?.details)
      ? payload.error.details[0]?.message
      : null;
    const message =
      firstDetail ||
      payload?.error?.message ||
      payload?.detail ||
      `Request failed (${response.status})`;
    const error = new Error(message);
    error.status = response.status;
    error.code = payload?.error?.code || "API_ERROR";
    error.details = payload?.error?.details || null;
    throw error;
  }

  return payload;
}

export async function downloadAuthenticatedFile(endpoint, filename) {
  const token = getStoredToken();
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    throw new Error(payload?.error?.message || "Failed to download attachment");
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
