/* =========================================================
   script.js: LureLens front page (no frameworks)
   1) API address  2) Icons, nav, theme  3) Checker form  4) Result card
   ========================================================= */

/* ---------- 1) API address ----------
   - On your own computer (localhost, any port, e.g. Live Server) -> the local API on port 8000
   - In GitHub Codespaces (…-5500.app.github.dev) -> the same codespace on port 8000
   - On the live site -> PUBLIC_API_URL (empty until the API is deployed) */
const PUBLIC_API_URL = "";

function apiBase() {
  const { hostname, protocol } = window.location;
  if (hostname === "localhost" || hostname === "127.0.0.1" || hostname === "") {
    return "http://localhost:8000";
  }
  if (hostname.endsWith(".app.github.dev") && hostname.includes("-5500.")) {
    return protocol + "//" + hostname.replace("-5500.", "-8000.");
  }
  return PUBLIC_API_URL;
}
const API_URL = apiBase();

/* ---------- 2) Icons, nav, theme ---------- */
function drawIcons() {
  if (window.lucide) window.lucide.createIcons();
}
drawIcons();

// Thin line under the nav once the page is scrolled
const nav = document.getElementById("nav");
window.addEventListener("scroll", () => nav.classList.toggle("scrolled", window.scrollY > 8));

// Dark / light toggle (dark by default). Storage can be blocked, so it is wrapped.
const themeBtn = document.getElementById("themeBtn");
function setThemeLabel() {
  const light = document.documentElement.dataset.theme === "light";
  themeBtn.setAttribute("aria-label", light ? "Switch to dark mode" : "Switch to light mode");
}
themeBtn.addEventListener("click", () => {
  const root = document.documentElement;
  const light = root.dataset.theme !== "light";
  if (light) root.dataset.theme = "light";
  else delete root.dataset.theme;
  try {
    if (light) localStorage.setItem("lurelens-theme", "light");
    else localStorage.removeItem("lurelens-theme");
  } catch (e) { /* not remembered, page still works */ }
  setThemeLabel();
});
setThemeLabel();

/* ---------- 3) Checker form ---------- */
const form = document.getElementById("checkForm");
const input = document.getElementById("urlInput");
const statusEl = document.getElementById("status");
const checkBtn = document.getElementById("checkBtn");
const resultEl = document.getElementById("result");

// Example chips fill the box and check right away
document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    input.value = chip.dataset.url;
    form.requestSubmit();
  });
});

form.addEventListener("submit", (event) => {
  event.preventDefault(); // stay on the page
  const url = input.value.trim();
  if (url) checkUrl(url);
});

// Status line under the form: "Checking…" or an error
function setStatus(text, isError) {
  statusEl.hidden = !text;
  statusEl.classList.toggle("error", !!isError);
  statusEl.replaceChildren();
  if (!text) return;
  statusEl.append(icon(isError ? "triangle-alert" : "loader-circle", isError ? "" : "spin"), text);
  drawIcons();
}

async function checkUrl(url) {
  if (!API_URL) {
    setStatus("The live API is not deployed yet. Run the site locally to try it.", true);
    return;
  }
  checkBtn.disabled = true;
  setStatus("Checking…");
  try {
    const response = await fetch(API_URL + "/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: url }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail ? String(data.detail) : "API error " + response.status);
    showResult(data);
    setStatus("");
  } catch (err) {
    const offline = err instanceof TypeError; // fetch itself failed: API not running
    setStatus(offline ? "Could not reach the API at " + API_URL + ". Is it running?" : err.message, true);
  } finally {
    checkBtn.disabled = false;
  }
}

/* ---------- 4) Result card ----------
   Every text from the API goes in with textContent, never innerHTML,
   so a URL containing HTML cannot run code on this page. */
const VERDICTS = {
  safe: { label: "Looks safe", icon: "shield-check" },
  suspicious: { label: "Suspicious", icon: "shield-alert" },
  likely_phishing: { label: "Likely phishing", icon: "shield-x" },
};
const SEVERITY_ICON = { high: "octagon-alert", medium: "triangle-alert", low: "info" };

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}
function icon(name, extraClass) {
  const i = el("i", "icon" + (extraClass ? " " + extraClass : ""));
  i.setAttribute("data-lucide", name);
  return i;
}

function showResult(data) {
  const m = data.model;
  const v = VERDICTS[data.verdict];

  // Verdict: icon + text label (never colour alone)
  const verdict = document.getElementById("verdict");
  verdict.className = "verdict " + data.verdict;
  verdict.replaceChildren(icon(v.icon), v.label);
  document.getElementById("resultHost").textContent = data.host;

  // One short line: probability and who decided
  const meta = document.getElementById("resultMeta");
  const source = data.verdict_source === "well_known_list"
    ? "Decided by the well-known sites list"
    : "Decided by the model";
  meta.replaceChildren("Phishing probability ",
                       el("span", "mono", Math.round(m.phishing_probability * 100) + "%"),
                       " · " + source);

  // Top reasons: the list's reason when the list decided, otherwise the model's top 3
  const reasons = document.getElementById("reasons");
  reasons.replaceChildren();
  if (data.verdict_source === "well_known_list") {
    reasons.append(el("li", "", data.well_known.domain + " is one of the 10,000 most visited sites (Tranco list)."));
  } else {
    m.reasons.forEach((r) => reasons.append(el("li", "", r.text)));
  }
  if (!reasons.children.length) {
    reasons.append(el("li", "empty", "No single strong reason; the score is spread across features."));
  }

  // Rule warnings: shown only when there are any
  const warnings = document.getElementById("warnings");
  warnings.replaceChildren();
  data.warnings.forEach((w) => {
    const li = el("li", w.severity);
    li.append(icon(SEVERITY_ICON[w.severity]), el("span", "", w.text));
    warnings.append(li);
  });
  document.getElementById("warningsBlock").hidden = data.warnings.length === 0;

  resultEl.hidden = false;
  drawIcons();
  resultEl.scrollIntoView({ behavior: "smooth", block: "nearest" });
}
