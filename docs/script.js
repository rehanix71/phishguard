/* =========================================================
   script.js: LureLens front page (no frameworks)
   1) API address  2) Icons, nav, theme  3) Checker form  4) Result card
   5) Show details: explain chart
   ========================================================= */

/* ---------- 1) API address ----------
   - On your own computer (localhost, any port, e.g. Live Server) -> the local API on port 8000
   - In GitHub Codespaces (…-5500.app.github.dev) -> the same codespace on port 8000
   - Anywhere else (the live site on Vercel) -> the API on Render */
const PUBLIC_API_URL = "https://lurelens-api.onrender.com";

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

// The animated "How it works" flow (flow.js) asks the same API
if (window.LureLensFlow) window.LureLensFlow.mount(document.getElementById("flowDemo"), { apiBase: API_URL });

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

// Status line under the form. kind: "loading", "offline" or "error"
const STATUS_ICON = { loading: "loader-circle", offline: "cloud-off", error: "triangle-alert" };
function setStatus(text, kind) {
  statusEl.hidden = !text;
  statusEl.classList.toggle("error", kind !== "loading");
  statusEl.replaceChildren();
  if (!text) return;
  statusEl.append(icon(STATUS_ICON[kind], kind === "loading" ? "spin" : ""), text);
  drawIcons();
}

const OFFLINE_MESSAGE = "The checker is offline, try again soon.";
const BAD_URL_MESSAGE = "That does not look like a link. Check it and try again.";
// The free Render service sleeps after 15 idle minutes and needs about a minute to wake up.
const TIMEOUT_MS = 90000;
const SLOW_MS = 6000; // after this, explain the wait

async function checkUrl(url) {
  checkBtn.disabled = true;
  setStatus("Checking…", "loading");
  let data = null;
  let problem = null; // [message, kind]

  if (!API_URL) {
    problem = [OFFLINE_MESSAGE, "offline"]; // live API not deployed yet
  } else {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
    const slowTimer = setTimeout(() => setStatus("Waking up the checker, this can take up to a minute…", "loading"), SLOW_MS);
    try {
      const response = await fetch(API_URL + "/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: url }),
        signal: controller.signal,
      });
      const body = await response.json().catch(() => null);
      if (response.ok && body) {
        data = body;
      } else if (response.status >= 500 || !body) {
        problem = [OFFLINE_MESSAGE, "offline"]; // server error or not our API
      } else {
        // 4xx: our API explains what is wrong with the URL in "detail"
        problem = [typeof body.detail === "string" ? body.detail : BAD_URL_MESSAGE, "error"];
      }
    } catch (err) {
      // network error, CORS, or timeout: the API could not be reached
      console.warn("LureLens API not reachable at " + API_URL, err);
      problem = [OFFLINE_MESSAGE, "offline"];
    } finally {
      clearTimeout(timer);
      clearTimeout(slowTimer);
    }
  }

  checkBtn.disabled = false;
  if (data) {
    setStatus("");
    showResult(data);
  } else {
    resultEl.hidden = true; // do not leave an old result next to the message
    setStatus(problem[0], problem[1]);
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

  showChart(data);
  resultEl.hidden = false;
  drawIcons();
  resultEl.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

/* ---------- 5) Show details: explain chart ----------
   Uses model.contributions from the API: one "what-if" effect per feature,
   already sorted by size. Bars grow from the middle line:
   right = pushes towards phishing, left = pushes towards safe. */
const CHART_ROWS = 8;
const MIN_SCALE = 0.05; // so tiny effects do not look huge

function showChart(data) {
  const m = data.model;
  const rows = (m.contributions || []).slice(0, CHART_ROWS);
  const details = document.getElementById("details");
  details.open = false; // closed for every new check
  details.hidden = rows.length === 0;
  if (!rows.length) return;

  let title = "Why the model scored it " + Math.round(m.phishing_probability * 100) + "%";
  if (data.verdict_source === "well_known_list") title += " (the well-known list decided this one)";
  document.getElementById("explainTitle").textContent = title;

  const scale = Math.max(MIN_SCALE, ...rows.map((c) => Math.abs(c.effect)));
  const chart = document.getElementById("chart");
  chart.replaceChildren();
  rows.forEach((c) => {
    const points = Math.round(c.effect * 100);
    const sign = points > 0 ? "+" : points < 0 ? "−" : "";
    const track = el("span", "bar-track");
    track.setAttribute("aria-hidden", "true");
    const bar = el("span", "bar " + (c.effect >= 0 ? "up" : "down"));
    bar.style.width = (Math.abs(c.effect) / scale) * 50 + "%"; // 50% = half the track
    track.append(bar);
    const row = el("li", "bar-row");
    row.append(el("span", "bar-label", c.label), track, el("span", "bar-value", sign + Math.abs(points) + " pts"));
    chart.append(row);
  });
}
