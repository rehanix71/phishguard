/* =========================================================
   script.js: LureLens page (no frameworks)
   1) API address  2) Icons + nav  3) Checker form  4) Result card
   5) Explain chart
   ========================================================= */

/* ---------- 1) API address ----------
   - On your own computer (localhost, any port, e.g. Live Server) -> the local API on port 8000
   - In GitHub Codespaces (…-5500.app.github.dev) -> the same codespace on port 8000
   - On the live site                   -> PUBLIC_API_URL (empty until the API is deployed) */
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

/* ---------- 2) Icons + nav ---------- */
function drawIcons() {
  if (window.lucide) window.lucide.createIcons();
}
drawIcons();

// Thin line under the nav once the page is scrolled
const nav = document.getElementById("nav");
window.addEventListener("scroll", () => nav.classList.toggle("scrolled", window.scrollY > 8));

// Browser storage can be blocked (private mode), so every use is wrapped
function store(key, value) {
  try {
    if (value === undefined) return localStorage.getItem(key);
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch (e) { /* storage blocked: the page still works, nothing is remembered */ }
  return null;
}

// Dark / light toggle (dark by default, choice remembered)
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
  store("lurelens-theme", light ? "light" : null);
  setThemeLabel();
});
setThemeLabel();

/* ---------- 3) Checker form ---------- */
const form = document.getElementById("checkForm");
const input = document.getElementById("urlInput");

// Example chips fill the box and check right away
document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    input.value = chip.dataset.url;
    form.requestSubmit();
  });
});

const statusEl = document.getElementById("status");
const checkBtn = document.getElementById("checkBtn");
const resultEl = document.getElementById("result");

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
const pct = (p) => Math.round(p * 100) + "%";

// Small helpers to build elements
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
  document.getElementById("summary").textContent = data.summary;

  // Numbers
  document.getElementById("probValue").textContent = pct(m.phishing_probability);
  document.getElementById("confValue").textContent = pct(m.confidence);
  const source = document.getElementById("sourceValue");
  if (data.verdict_source === "well_known_list") {
    source.textContent = "Well-known list (Tranco #" + data.well_known.rank.toLocaleString() +
      "). Model alone: " + VERDICTS[m.band].label.toLowerCase();
  } else {
    source.textContent = "Model (hostname only)";
  }

  // Probability bar, coloured by the model band
  const fill = document.getElementById("meterFill");
  fill.style.width = Math.max(2, m.phishing_probability * 100) + "%";
  fill.style.background = { safe: "var(--safe-fill)", suspicious: "var(--warning-fill)",
                            likely_phishing: "var(--danger-fill)" }[m.band];

  // Top 3 reasons
  const reasons = document.getElementById("reasons");
  reasons.replaceChildren();
  if (m.reasons.length === 0) {
    reasons.append(el("li", "empty", "No single strong reason; the score is spread across features."));
  }
  m.reasons.forEach((r) => {
    const li = el("li");
    const sign = r.effect >= 0 ? "+" : "−";
    li.append(el("span", "", r.text),
              el("span", "effect", sign + Math.abs(Math.round(r.effect * 100)) + " pts"));
    reasons.append(li);
  });

  // Rule warnings
  const warnings = document.getElementById("warnings");
  warnings.replaceChildren();
  if (data.warnings.length === 0) {
    warnings.append(el("li", "empty", "No rule-based warnings for this URL."));
  }
  data.warnings.forEach((w) => {
    const li = el("li", w.severity);
    const text = el("span");
    text.append(el("span", "sev", w.severity), w.text);
    li.append(icon(SEVERITY_ICON[w.severity]), text);
    warnings.append(li);
  });

  document.getElementById("disclaimer").textContent = data.disclaimer;
  resultEl.hidden = false;
  showChart(m);
  drawIcons();
  resultEl.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

/* ---------- 5) Explain panel: diverging bar chart ----------
   One row per feature (8 biggest effects). Bars grow from the middle line:
   right = pushes towards phishing, left = pushes towards safe. */
const CHART_ROWS = 8;
const MIN_SCALE = 0.05; // so tiny effects do not look huge

function showChart(m) {
  const rows = m.contributions.slice(0, CHART_ROWS);
  const scale = Math.max(MIN_SCALE, ...rows.map((c) => Math.abs(c.effect)));
  document.getElementById("explainTitle").textContent =
    "Why the model scored it " + pct(m.phishing_probability);

  const chart = document.getElementById("chart");
  chart.replaceChildren();
  rows.forEach((c) => {
    const row = el("div", "bar-row");
    const track = el("div", "bar-track");
    const bar = el("div", "bar " + (c.effect >= 0 ? "up" : "down"));
    bar.style.width = (Math.abs(c.effect) / scale) * 50 + "%"; // 50% = half the track
    track.append(bar);
    const points = Math.round(c.effect * 100);
    row.append(el("span", "bar-label", c.label), track,
               el("span", "bar-value", (points > 0 ? "+" : points < 0 ? "−" : "") + Math.abs(points) + " pts"));
    row.title = c.feature;
    chart.append(row);
  });
  document.getElementById("explain").hidden = false;
}
