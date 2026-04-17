const API_BASE = 'http://localhost:8000';
const WS_BASE = 'ws://localhost:8000';

// ─── HTTP API ────────────────────────────────────────────────────────────────

export async function apiFetch(path, options = {}) {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API error ${res.status}: ${text}`);
  }
  return res.json();
}

// ─── Dashboard API ───────────────────────────────────────────────────────────

export const dashboardApi = {
  getSummary: () => apiFetch('/api/dashboard/summary'),
  getSeverityDistribution: () => apiFetch('/api/dashboard/severity-distribution'),
  getTimeline: (hours = 24) => apiFetch(`/api/dashboard/timeline?hours=${hours}`),
  getHeatmap: () => apiFetch('/api/dashboard/heatmap'),
  getRecentAlerts: (limit = 20) => apiFetch(`/api/dashboard/recent-alerts?limit=${limit}`),
};

// ─── Incidents API ───────────────────────────────────────────────────────────

export const incidentsApi = {
  list: (params = {}) => {
    const query = new URLSearchParams(params).toString();
    return apiFetch(`/api/incidents?${query}`);
  },
  get: (id) => apiFetch(`/api/incidents/${id}`),
  update: (id, data) => apiFetch(`/api/incidents/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(data),
  }),
  delete: (id) => apiFetch(`/api/incidents/${id}`, { method: 'DELETE' }),
  getStats: () => apiFetch('/api/incidents/stats'),
};

// ─── Video API ───────────────────────────────────────────────────────────────

export const videoApi = {
  upload: async (file, name = '') => {
    const formData = new FormData();
    formData.append('file', file);
    if (name) formData.append('name', name);

    const res = await fetch(`${API_BASE}/api/video/upload`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) throw new Error(`Upload failed: ${res.status}`);
    return res.json();
  },
  listSources: () => apiFetch('/api/video/sources'),
  getSource: (id) => apiFetch(`/api/video/sources/${id}`),
  stopSource: (id) => apiFetch(`/api/video/sources/${id}`, { method: 'DELETE' }),
  startStream: (data) => apiFetch('/api/video/stream', {
    method: 'POST',
    body: JSON.stringify(data),
  }),
};

// ─── Alerts API ──────────────────────────────────────────────────────────────

export const alertsApi = {
  list: (params = {}) => {
    const query = new URLSearchParams(params).toString();
    return apiFetch(`/api/alerts?${query}`);
  },
  acknowledge: (id, by) => apiFetch(`/api/alerts/${id}/acknowledge`, {
    method: 'PATCH',
    body: JSON.stringify({ acknowledged_by: by }),
  }),
};

// ─── Reports API ─────────────────────────────────────────────────────────────

export const reportsApi = {
  generate: (incidentId) => apiFetch(`/api/reports/generate/${incidentId}`),
  list: () => apiFetch('/api/reports'),
  downloadUrl: (reportId) => `${API_BASE}/api/reports/download/${reportId}`,
};

// ─── System API ──────────────────────────────────────────────────────────────

export const systemApi = {
  health: () => apiFetch('/health'),
  agentStatus: () => apiFetch('/api/agents/status'),
};

// ─── WebSocket ───────────────────────────────────────────────────────────────

export function createEventsSocket() {
  return new WebSocket(`${WS_BASE}/ws/events`);
}

export function createVideoSocket(sourceId) {
  return new WebSocket(`${WS_BASE}/ws/video/${sourceId}`);
}
