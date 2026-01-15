/* =========================
   Shared helpers (MVP)
   ========================= */

export function qs(id) {
  return document.getElementById(id);
}

export function logTo(textareaEl, msg) {
  const now = new Date().toLocaleTimeString();
  textareaEl.value += `[${now}] ${msg}\n`;
  textareaEl.scrollTop = textareaEl.scrollHeight;
}

export function getAccessToken() {
  return localStorage.getItem("accessToken") || "";
}

export function setAccessToken(token) {
  localStorage.setItem("accessToken", token);
}

export function clearAccessToken() {
  localStorage.removeItem("accessToken");
}

export function setFlag(name, value) {
  localStorage.setItem(name, value ? "1" : "0");
}

export function getFlag(name) {
  return (localStorage.getItem(name) || "0") === "1";
}

export function redirect(path) {
  window.location.href = path;
}

export function apiUrl(path) {
  // نفس الدومين بتاع Django عشان نتفادى CORS
  return path;
}

/**
 * Lightweight fetch wrapper
 * - returns { ok, status, data }
 */
export async function apiFetch(url, options = {}) {
  const res = await fetch(url, options);
  let data = {};
  try { data = await res.json(); } catch { data = {}; }
  return { ok: res.ok, status: res.status, data };
}
