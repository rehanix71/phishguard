/* =========================================================
   script.js: small helpers for the page (no libraries)
   1) Mobile menu  2) Highlight the current section in the nav
   3) Click a figure to enlarge it  4) Threshold toggle
   5) PhishGuard live demo (calls the API)
   ========================================================= */

/* ---------- CONFIG: change this after deploying the backend ---------- */
const CONFIG = {
  // Hugging Face Space URL, e.g. "https://your-name-phishguard.hf.space"
  // For local testing use "http://127.0.0.1:7860"
  API_URL: "http://127.0.0.1:7860",
};

/* ---------- 1) Mobile menu (hamburger button) ---------- */
const navToggle = document.getElementById("navToggle");
const navLinks = document.getElementById("navLinks");

navToggle.addEventListener("click", () => {
  const isOpen = navLinks.classList.toggle("open");
  navToggle.setAttribute("aria-expanded", isOpen);
});

// Close the menu after a link is tapped (phones)
navLinks.querySelectorAll("a").forEach((link) => {
  link.addEventListener("click", () => {
    navLinks.classList.remove("open");
    navToggle.setAttribute("aria-expanded", "false");
  });
});

/* ---------- 2) Highlight the nav link of the section on screen ---------- */
const sections = document.querySelectorAll("main section[id]");

// IntersectionObserver tells us when a section enters the middle of the screen
const observer = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      navLinks.querySelectorAll("a").forEach((a) => {
        a.classList.toggle("active", a.getAttribute("href") === "#" + entry.target.id);
      });
    });
  },
  { rootMargin: "-45% 0px -50% 0px" } // "middle band" of the screen
);
sections.forEach((s) => observer.observe(s));

/* ---------- 3) Click a figure to see it full screen ---------- */
// Create one viewer element and reuse it for every figure
const lightbox = document.createElement("div");
lightbox.className = "lightbox";
lightbox.innerHTML = '<img alt="">';
document.body.appendChild(lightbox);
const lightboxImg = lightbox.querySelector("img");

document.querySelectorAll(".figure .paper img").forEach((img) => {
  img.addEventListener("click", () => {
    lightboxImg.src = img.src;
    lightboxImg.alt = img.alt;
    lightbox.classList.add("open");
  });
});

// Close on click or with the Escape key
lightbox.addEventListener("click", () => lightbox.classList.remove("open"));
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") lightbox.classList.remove("open");
});

/* ---------- 4) Threshold toggle (0.5 vs 0.3) ---------- */
// The real numbers live in each button's data-* attributes in index.html,
// e.g. data-missed="158". In JS they are read with button.dataset.missed
const toggleButtons = document.querySelectorAll(".toggle-btn");
const outputs = {
  missed: document.getElementById("tMissed"),
  alarms: document.getElementById("tAlarms"),
  recall: document.getElementById("tRecall"),
  precision: document.getElementById("tPrecision"),
};

toggleButtons.forEach((button) => {
  button.addEventListener("click", () => {
    // Mark only the clicked button as selected
    toggleButtons.forEach((b) => {
      b.classList.toggle("active", b === button);
      b.setAttribute("aria-pressed", b === button);
    });

    // Copy the numbers into the cards, with a short fade
    Object.keys(outputs).forEach((key) => {
      const el = outputs[key];
      el.classList.add("flash");
      setTimeout(() => {
        el.textContent = button.dataset[key];
        el.classList.remove("flash");
      }, 150);
    });
  });
});

/* ---------- 5) PhishGuard live demo ---------- */
const demoForm = document.getElementById("demoForm");
const urlInput = document.getElementById("urlInput");
const checkBtn = document.getElementById("checkBtn");
const demoResult = document.getElementById("demoResult");
const demoStatus = document.getElementById("demoStatus");

// Example chips: clicking one fills the input and checks it
document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    urlInput.value = chip.dataset.url;
    checkUrl(chip.dataset.url);
  });
});

// Form submit = user pressed Enter or clicked "Check"
demoForm.addEventListener("submit", (e) => {
  e.preventDefault(); // stop the page from reloading
  checkUrl(urlInput.value.trim());
});

// Show a short status message (optionally as an error)
function setStatus(message, isError) {
  demoStatus.hidden = !message;
  demoStatus.textContent = message || "";
  demoStatus.classList.toggle("error", !!isError);
}

async function checkUrl(url) {
  if (!url) return;
  checkBtn.disabled = true;
  demoResult.hidden = true;
  setStatus("Checking…", false);

  try {
    // Send the URL to the API as JSON and wait for the answer
    const response = await fetch(CONFIG.API_URL + "/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: url }),
    });
    if (!response.ok) throw new Error("API returned " + response.status);
    showResult(await response.json());
    setStatus("", false);
  } catch (err) {
    // Most common cause: the API is not running or not deployed yet
    setStatus(
      "Could not reach the API at " + CONFIG.API_URL +
      ". Start the backend or set API_URL in script.js. (" + err.message + ")",
      true
    );
  } finally {
    checkBtn.disabled = false;
  }
}

function showResult(data) {
  // API v3: verdict is "safe" | "suspicious" | "likely_phishing"
  const isPhish = data.verdict !== "safe";
  const percent = Math.round(data.model.phishing_probability * 100);
  const badgeText = { safe: "Looks safe", suspicious: "Suspicious", likely_phishing: "Likely phishing" };

  // Badge: text + color
  const badge = document.getElementById("resultBadge");
  badge.textContent = badgeText[data.verdict];
  badge.className = "result-badge " + (isPhish ? "is-phish" : "is-legit");
  document.getElementById("resultHost").textContent = data.host;

  // Confidence bar: width = probability, color red for phishing
  document.getElementById("confValue").textContent = percent + "%";
  const fill = document.getElementById("confFill");
  fill.style.width = percent + "%";
  fill.style.background = isPhish ? "var(--phish)" : "var(--good)";

  // Reasons list
  const list = document.getElementById("resultReasons");
  list.innerHTML = ""; // clear the previous result
  if (data.model.reasons.length === 0) {
    list.innerHTML = "<li>No single strong reason; the decision is spread across features.</li>";
  }
  data.model.reasons.forEach((reason) => {
    const sign = reason.effect >= 0 ? "+" : "";
    const li = document.createElement("li");
    li.innerHTML =
      "<span>" + reason.text + "</span>" +
      "<span class='effect'>" + sign + reason.effect.toFixed(2) + "</span>";
    list.appendChild(li);
  });

  document.getElementById("resultDisclaimer").textContent = data.disclaimer;
  demoResult.hidden = false;
}
