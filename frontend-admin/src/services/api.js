/**
 * API service wrapper untuk Admin Panel.
 *
 * Base URL dibaca dari env variable VITE_API_BASE_URL (di-set saat build/dev),
 * dengan fallback ke localhost:8000.
 */
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function handleResponse(res) {
  if (!res.ok) {
    let detail = `Request gagal dengan status ${res.status}`;
    try {
      const body = await res.json();
      if (body.detail) detail = body.detail;
    } catch (e) {
      /* ignore parse error */
    }
    throw new Error(detail);
  }
  return res.json();
}

// ------------------------------------------------------------------
// Documents
// ------------------------------------------------------------------
export async function fetchDocuments(tenantId) {
  const url = new URL(`${API_BASE_URL}/api/admin/documents`);
  if (tenantId) url.searchParams.set("tenant_id", tenantId);

  const res = await fetch(url);
  return handleResponse(res);
}

export async function uploadDocument(file, tenantId) {
  const url = new URL(`${API_BASE_URL}/api/admin/documents`);
  if (tenantId) url.searchParams.set("tenant_id", tenantId);

  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(url, {
    method: "POST",
    body: formData,
  });
  return handleResponse(res);
}

export async function deleteDocument(documentId) {
  const res = await fetch(`${API_BASE_URL}/api/admin/documents/${documentId}`, {
    method: "DELETE",
  });
  return handleResponse(res);
}

// ------------------------------------------------------------------
// Chat history
// ------------------------------------------------------------------
export async function fetchChatSessions(tenantId, limit = 50) {
  const url = new URL(`${API_BASE_URL}/api/admin/chat-sessions`);
  if (tenantId) url.searchParams.set("tenant_id", tenantId);
  url.searchParams.set("limit", String(limit));

  const res = await fetch(url);
  return handleResponse(res);
}

export async function fetchChatHistory(sessionId, tenantId) {
  const url = new URL(`${API_BASE_URL}/api/admin/chat-history/${sessionId}`);
  if (tenantId) url.searchParams.set("tenant_id", tenantId);

  const res = await fetch(url);
  return handleResponse(res);
}

// ------------------------------------------------------------------
// Health
// ------------------------------------------------------------------
export async function fetchHealth() {
  const res = await fetch(`${API_BASE_URL}/health`);
  return handleResponse(res);
}

export { API_BASE_URL };
