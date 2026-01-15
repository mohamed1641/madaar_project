/* =========================
   Page 2: Upload PDF
   - Requires access token
   - Uploads file to /api/v1/pdf/upload/
   - Redirects to chat.html on success
   ========================= */

import { qs, apiFetch, apiUrl, getAccessToken, setFlag, logTo, redirect, clearAccessToken } from "./utils.js";
import { initTheme } from "./theme.js";

// Init theme button
initTheme();

const logArea = qs("log");
const uploadStatus = qs("uploadStatus");

function setStatus(type, text){
  uploadStatus.className = "notice " + (type || "");
  uploadStatus.textContent = "Status: " + text;
}

function requireAuth(){
  const token = getAccessToken();
  if (!token) {
    setStatus("warn", "Not logged in → redirecting to Login...");
    setTimeout(() => redirect("/"), 300);
    return false;
  }
  return true;
}

qs("btnBack").addEventListener("click", () => {
  // رجوع للوجين = مسح التوكن علشان يبقى واضح
  clearAccessToken();
  setFlag("pdfUploaded", false);
  redirect("/");
});

qs("btnUpload").addEventListener("click", async () => {
  if (!requireAuth()) return;

  const token = getAccessToken();
  const file = qs("pdfFile").files?.[0];

  if (!file) {
    setStatus("warn", "اختار PDF");
    return;
  }

  if (file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")) {
    setStatus("warn", "الملف مش باين إنه PDF");
    return;
  }

  setStatus("", "uploading...");
  logTo(logArea, "Uploading PDF...");

  const form = new FormData();
  form.append("file", file);

  const { ok, status, data } = await apiFetch(apiUrl("/api/v1/pdf/upload/"), {
    method: "POST",
    headers: { "Authorization": `Bearer ${token}` },
    body: form,
  });

  if (!ok) {
    logTo(logArea, `Upload failed HTTP ${status}: ${JSON.stringify(data)}`);
    if (status === 401) {
      setStatus("err", "Unauthorized (token invalid/expired) → back to login");
      setTimeout(() => redirect("/"), 400);
    } else {
      setStatus("err", `Upload failed (HTTP ${status})`);
    }
    return;
  }

  setFlag("pdfUploaded", true);
  setStatus("ok", "uploaded & indexed ✅  (redirecting to chat...)");
  logTo(logArea, "Upload OK.");

  setTimeout(() => redirect("/chat/"), 400);
});

// On load
requireAuth();
setStatus("", "-");
