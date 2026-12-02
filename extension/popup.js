/* =========================================================
   popup.js: LureLens extension popup (no frameworks)
   1) Setup  2) Theme  3) Which URL to show  4) Check  5) Result
   The URL is only sent to the API when you click Check, or when you
   choose "Check this link with LureLens" on a link.
   ========================================================= */

/* ---------- 1) Setup ---------- */
const API_URL = "https://lurelens-api.onrender.com";

// The free API sleeps after 15 idle minutes and needs about a minute to wake up
const TIMEOUT_MS = 90000;
const SLOW_MS = 6000;
const OFFLINE_MESSAGE = "The checker is offline, try again soon.";
const BAD_URL_MESSAGE = "That does not look like a link. Check it and try again.";

const $ = (id) => document.getElementById(id);
const form = $("checkForm");
const input = $("urlInput");
const checkBtn = $("checkBtn");
const statusEl = $("status");
const resultEl = $("result");

// Put the Lucide icons into every <span data-icon="name">
function drawIcons(root) {
  (root || document).querySelectorAll("[data-icon]").forEach((span) => {
    if (!span.firstChild || span.firstChild.nodeType === Node.TEXT_NODE) span.prepend(icon(span.dataset.icon));
  });
}
drawIcons();

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

/* ---------- 2) Theme: dark by default, choice kept in chrome.storage.local ---------- */
const themeBtn = $("themeBtn");
function applyTheme(light) {
  if (light) document.documentElement.dataset.theme = "light";
  else delete document.documentElement.dataset.theme;
  themeBtn.setAttribute("aria-label", light ? "Switch to dark mode" : "Switch to light mode");
}
chrome.storage.local.get("theme").then(({ theme }) => applyTheme(theme === "light"));
themeBtn.addEventListener("click", () => {
  const light = document.documentElement.dataset.theme !== "light";
  applyTheme(light);
  chrome.storage.local.set({ theme: light ? "light" : "dark" });
});

/* ---------- 3) Which URL to show ----------
   - A link you right-clicked ("Check this link with LureLens"): checked right away.
   - Otherwise the current tab's address (readable thanks to activeTab), checked
     when you click Check. */
const isWebUrl = (url) => /^https?:\/\//i.test(url || "");

function showUrl(url, caption) {
  input.value = url;
  $("urlCaption").textContent = caption;
}

async function takePendingLink() {
  const { pendingUrl } = await chrome.storage.session.get("pendingUrl");
  if (!pendingUrl) return false;
  await chrome.storage.session.remove("pendingUrl");
  showUrl(pendingUrl, "Link you right-clicked");
  $("note").hidden = true;
  checkUrl(pendingUrl);
  return true;
}

async function init() {
  // The toolbar mark set by background.js has done its job
  chrome.action.setBadgeText({ text: "" });
  chrome.action.setTitle({ title: "Check this page with LureLens" });

  if (await takePendingLink()) return;

  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (tab && isWebUrl(tab.url)) {
    showUrl(tab.url, "This page");
  } else {
    showUrl("", "Link to check");
    const note = $("note");
    note.textContent = "Browser pages and files cannot be checked. Paste a link, or right-click a link on a website.";
    note.hidden = false;
  }
  input.focus();
}

// The right-click can save the link a moment after the popup has opened
chrome.storage.onChanged.addListener((changes, area) => {
  if (area === "session" && changes.pendingUrl && changes.pendingUrl.newValue) takePendingLink();
});

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const url = input.value.trim();
  if (url) checkUrl(url);
});

/* ---------- 4) Check ---------- */
const STATUS_ICON = { loading: "loader-circle", offline: "cloud-off", error: "triangle-alert" };
function setStatus(text, kind) {
  statusEl.hidden = !text;
  statusEl.classList.toggle("error", kind !== "loading");
  statusEl.replaceChildren();
  if (text) statusEl.append(icon(STATUS_ICON[kind], kind === "loading" ? "spin" : ""), el("span", "", text));
}

async function checkUrl(url) {
  checkBtn.disabled = true;
  resultEl.hidden = true;
  setStatus("Checking…", "loading");
  let data = null;
  let problem = null; // [message, kind]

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
    if (response.ok && body) data = body;
    else if (response.status >= 500 || !body) problem = [OFFLINE_MESSAGE, "offline"];
    else problem = [typeof body.detail === "string" ? body.detail : BAD_URL_MESSAGE, "error"];
  } catch (err) {
    console.warn("LureLens API not reachable", err); // network error, CORS or timeout
    problem = [OFFLINE_MESSAGE, "offline"];
  } finally {
    clearTimeout(timer);
    clearTimeout(slowTimer);
    checkBtn.disabled = false;
  }

  if (data) {
    setStatus("");
    showResult(data);
  } else {
    setStatus(problem[0], problem[1]);
  }
}

/* ---------- 5) Result ----------
   Every text from the API goes in with textContent, never innerHTML. */
const VERDICTS = {
  safe: { label: "Looks safe", icon: "shield-check" },
  suspicious: { label: "Suspicious", icon: "shield-alert" },
  likely_phishing: { label: "Likely phishing", icon: "shield-x" },
};
const SEVERITY_ICON = { high: "octagon-alert", medium: "triangle-alert", low: "info" };

function showResult(data) {
  const m = data.model;
  const v = VERDICTS[data.verdict];

  // Verdict: icon + text label (never colour alone)
  const verdict = $("verdict");
  verdict.className = "verdict " + data.verdict;
  verdict.replaceChildren(icon(v.icon), v.label);
  $("resultHost").textContent = data.host;

  const source = data.verdict_source === "well_known_list" ? "Decided by the well-known sites list" : "Decided by the model";
  $("resultMeta").replaceChildren("Phishing probability ",
    el("span", "mono", Math.round(m.phishing_probability * 100) + "%"), " · " + source);

  // Top 3 reasons: the list's reason when the list decided, otherwise the model's
  const reasons = $("reasons");
  reasons.replaceChildren();
  if (data.verdict_source === "well_known_list") {
    reasons.append(el("li", "", data.well_known.domain + " is one of the 10,000 most visited sites (Tranco list)."));
  } else {
    m.reasons.slice(0, 3).forEach((r) => reasons.append(el("li", "", r.text)));
  }
  if (!reasons.children.length) {
    reasons.append(el("li", "empty", "No single strong reason; the score is spread across features."));
  }

  // Rule warnings: only when there are any
  const warnings = $("warnings");
  warnings.replaceChildren();
  data.warnings.forEach((w) => {
    const li = el("li", w.severity);
    li.append(icon(SEVERITY_ICON[w.severity]), el("span", "", w.text));
    warnings.append(li);
  });
  $("warningsBlock").hidden = data.warnings.length === 0;

  resultEl.hidden = false;
}

init();
