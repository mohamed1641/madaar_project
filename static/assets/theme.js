/* =========================
   Theme toggle (Light/Dark)
   - Uses body.light class
   - Persists preference in localStorage
   ========================= */

import { qs } from "./utils.js";

const KEY = "theme"; // "dark" | "light"

function applyTheme(theme){
  if (theme === "light") document.body.classList.add("light");
  else document.body.classList.remove("light");

  const btn = qs("themeToggle");
  if (btn){
    btn.textContent = (theme === "light") ? "🌙 دارك" : "☀️ لايت";
    btn.title = (theme === "light") ? "تبديل إلى الوضع الداكن" : "تبديل إلى الوضع الفاتح";
  }
}

function getTheme(){
  const saved = localStorage.getItem(KEY);
  if (saved === "light" || saved === "dark") return saved;
  return "dark";
}

function setTheme(theme){
  localStorage.setItem(KEY, theme);
  applyTheme(theme);
}

export function initTheme(){
  applyTheme(getTheme());

  const btn = qs("themeToggle");
  if (!btn) return;

  btn.addEventListener("click", () => {
    const current = getTheme();
    setTheme(current === "dark" ? "light" : "dark");
  });
}
