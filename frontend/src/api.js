const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

async function readJson(response) {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = data.detail;
    throw new Error(typeof detail === "string" ? detail : "Request failed");
  }
  return data;
}

export function login(username, password) {
  return fetch(`${API_BASE}/admin/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  }).then(readJson);
}

export function listDocuments(token) {
  return fetch(`${API_BASE}/admin/documents`, {
    headers: { Authorization: `Bearer ${token}` },
  }).then(readJson);
}

export function uploadDocument(token, file, type) {
  const form = new FormData();
  form.append("file", file);
  form.append("type", type);
  return fetch(`${API_BASE}/admin/documents`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: form,
  }).then(readJson);
}

export function listChunks(token, id) {
  return fetch(`${API_BASE}/admin/documents/${id}/chunks`, {
    headers: { Authorization: `Bearer ${token}` },
  }).then(readJson);
}

export function listIndexedDocuments() {
  return fetch(`${API_BASE}/assistant/documents`).then(readJson);
}

export function deleteDocument(token, id) {
  return fetch(`${API_BASE}/admin/documents/${id}`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${token}` },
  }).then(readJson);
}

export function askQuestion(question, lang, history) {
  return fetch(`${API_BASE}/assistant/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, lang, history }),
  }).then(readJson);
}

export function askVoice(blob, lang, history) {
  const form = new FormData();
  form.append("audio", blob, "question.webm");
  form.append("lang", lang);
  form.append("history", JSON.stringify(history));
  return fetch(`${API_BASE}/assistant/voice`, {
    method: "POST",
    body: form,
  }).then(readJson);
}

export function welcome(lang) {
  return fetch(`${API_BASE}/assistant/welcome?lang=${encodeURIComponent(lang)}`).then(readJson);
}
