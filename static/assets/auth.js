/* =========================
   Page 1: Login
   - Minimal JS
   - Stores JWT access token in LocalStorage for MVP
   - Redirects to upload.html on success
   ========================= */

import { qs, apiFetch, apiUrl, setAccessToken, setFlag, redirect } from "./utils.js";
import { initTheme } from "./theme.js";

// Init theme button
initTheme();

const authStatus = qs("authStatus");

function setStatus(type, text){
  authStatus.className = "notice " + (type || "");
  authStatus.textContent = "Status: " + text;
}

qs("btnLogin").addEventListener("click", async () => {
  const username = qs("loginUsername").value.trim();
  const password = qs("loginPassword").value;

  if (!username || !password) {
    setStatus("warn", "اكتب username و password");
    return;
  }

  setStatus("", "logging in...");

  // Backend expected: POST /api/v1/auth/login/ => {access, refresh}
  const { ok, status, data } = await apiFetch(apiUrl("/api/v1/auth/login/"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });

  if (!ok) {
    setStatus("err", `Login failed (HTTP ${status})`);
    return;
  }

  if (!data.access) {
    setStatus("err", "Login OK but missing access token in response");
    return;
  }

  setAccessToken(data.access);

  // Simple MVP flow control
  setFlag("pdfUploaded", false);

  setStatus("ok", "Login OK ✅  (redirecting...)");
  setTimeout(() => redirect("/upload/"), 350);
});
