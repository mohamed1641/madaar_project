/* =========================
   Page 3: Chat (WebSocket Streaming)
   - Requires access token
   - Requires pdfUploaded flag (simple MVP guard)
   ========================= */

import { qs, getAccessToken, getFlag, setFlag, logTo, redirect } from "./utils.js";
import { initTheme } from "./theme.js";

// Init theme button
initTheme();

const logArea = qs("log");
const wsStatus = qs("wsStatus");
const answer = qs("answer");

let ws = null;

function setStatus(type, text){
  wsStatus.className = "notice " + (type || "");
  wsStatus.textContent = "WS: " + text;
}

function requireAuthAndPdf(){
  const token = getAccessToken();
  if (!token) {
    logTo(logArea, "No token → redirecting to login");
    setTimeout(() => redirect("/"), 200);
    return false;
  }
  if (!getFlag("pdfUploaded")) {
    logTo(logArea, "No PDF uploaded flag → redirecting to upload");
    setTimeout(() => redirect("/upload/"), 200);
    return false;
  }
  return true;
}

function wsUrl(){
  const proto = (window.location.protocol === "https:") ? "wss" : "ws";
  const token = getAccessToken();
  return `${proto}://${window.location.host}/ws/chat/?token=${encodeURIComponent(token)}`;
}

qs("btnConnect").addEventListener("click", () => {
  if (!requireAuthAndPdf()) return;

  if (ws && ws.readyState === WebSocket.OPEN) {
    logTo(logArea, "WS already connected");
    return;
  }

  const url = wsUrl();
  logTo(logArea, "Connecting WS...");
  ws = new WebSocket(url);

  ws.onopen = () => {
    setStatus("ok", "connected ✅");
    logTo(logArea, "WS connected.");
  };

  ws.onclose = () => {
    setStatus("", "disconnected");
    logTo(logArea, "WS closed.");
  };

  ws.onerror = () => {
    setStatus("err", "error");
    logTo(logArea, "WS error.");
  };

  ws.onmessage = (evt) => {
    // Expected server messages:
    // {type:"token", value:"..."}
    // {type:"done"}
    // {type:"error", message:"..."}
    try {
      const msg = JSON.parse(evt.data);

      if (msg.type === "token") {
        answer.value += msg.value;
        answer.scrollTop = answer.scrollHeight;
      } else if (msg.type === "done") {
        answer.value += "\n";
        logTo(logArea, "Streaming done.");
      } else if (msg.type === "error") {
        logTo(logArea, "Server error: " + (msg.message || "unknown"));
      } else {
        logTo(logArea, "WS message: " + evt.data);
      }
    } catch {
      logTo(logArea, "WS raw: " + evt.data);
    }
  };
});

qs("btnDisconnect").addEventListener("click", () => {
  if (ws) ws.close();
});

qs("btnSend").addEventListener("click", () => {
  const q = qs("question").value.trim();
  if (!q) { logTo(logArea, "اكتب سؤال"); return; }
  if (!ws || ws.readyState !== WebSocket.OPEN) { logTo(logArea, "اتصل بالـWS الأول"); return; }

  answer.value = "";
  ws.send(JSON.stringify({ query: q }));
  logTo(logArea, "Sent query.");
});

qs("btnRestart").addEventListener("click", () => {
  // لو عايز ترفع PDF جديد
  setFlag("pdfUploaded", false);
  redirect("/upload/");
});

// On load
requireAuthAndPdf();
setStatus("", "disconnected");
