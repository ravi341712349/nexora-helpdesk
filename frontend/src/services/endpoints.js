import { apiRequest, downloadAuthenticatedFile } from "./api.js";

export const authApi = {
  register: (payload) =>
    apiRequest("/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload) =>
    apiRequest("/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  me: () => apiRequest("/auth/me"),
  updateProfile: (payload) =>
    apiRequest("/users/me", { method: "PATCH", body: JSON.stringify(payload) }),
};

export const categoryApi = {
  list: (includeInactive = false) =>
    apiRequest(`/categories?include_inactive=${includeInactive ? "true" : "false"}`),
  create: (payload) =>
    apiRequest("/categories", { method: "POST", body: JSON.stringify(payload) }),
  update: (id, payload) =>
    apiRequest(`/categories/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
};

export const ticketApi = {
  list: (params = {}) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== "") {
        query.set(key, String(value));
      }
    });
    return apiRequest(`/tickets?${query.toString()}`);
  },
  get: (id) => apiRequest(`/tickets/${id}`),
  create: (payload) =>
    apiRequest("/tickets", { method: "POST", body: JSON.stringify(payload) }),
  update: (id, payload) =>
    apiRequest(`/tickets/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  updateStatus: (id, payload) =>
    apiRequest(`/tickets/${id}/status`, { method: "PATCH", body: JSON.stringify(payload) }),
  assign: (id, assigned_agent_id) =>
    apiRequest(`/tickets/${id}/assign`, {
      method: "PATCH",
      body: JSON.stringify({ assigned_agent_id }),
    }),
  reopen: (id, reason) =>
    apiRequest(`/tickets/${id}/reopen`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    }),
  messages: (id) => apiRequest(`/tickets/${id}/messages`),
  addMessage: (id, payload) =>
    apiRequest(`/tickets/${id}/messages`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  uploadAttachment: (id, file) => {
    const formData = new FormData();
    formData.append("file", file);
    return apiRequest(`/tickets/${id}/attachments`, { method: "POST", body: formData });
  },
  downloadAttachment: (ticketId, attachmentId, filename) =>
    downloadAuthenticatedFile(
      `/tickets/${ticketId}/attachments/${attachmentId}/download`,
      filename
    ),
};

export const dashboardApi = {
  customer: () => apiRequest("/dashboard/customer"),
  agent: () => apiRequest("/dashboard/agent"),
};

export const adminApi = {
  dashboard: () => apiRequest("/admin/dashboard"),
  analytics: () => apiRequest("/admin/analytics"),
  users: (params = {}) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") query.set(k, String(v));
    });
    return apiRequest(`/admin/users?${query.toString()}`);
  },
  updateUser: (id, payload) =>
    apiRequest(`/admin/users/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  agents: () => apiRequest("/admin/agents"),
  createAgent: (payload) =>
    apiRequest("/admin/agents", { method: "POST", body: JSON.stringify(payload) }),
};
