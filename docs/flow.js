/* =========================================================
   flow.js: the animated "How it works" flow (no libraries)
   A "packet" with the URL travels from box to box. Each box lights up when
   the packet arrives, and the panel explains that step with the real data
   from the API answer (or a saved answer when the API is asleep/offline).

   Used by docs/index.html (live API) and docs/flow.html (offline, saved
   answers only). flow.html is built by tools/build_flow.py; after changing
   this file run:  app/.venv/bin/python tools/build_flow.py

   Usage: LureLensFlow.mount(element, { apiBase: "https://..." | null })
   ========================================================= */
(function () {
  "use strict";

  /* ---------- Icons (Lucide 0.468.0, ISC licence), built with DOM calls ---------- */
  const ICONS = {"skip-back":[["polygon",{"points":"19 20 9 12 19 4 19 20"}],["line",{"x1":"5","x2":"5","y1":"19","y2":"5"}]],"check":[["path",{"d":"M20 6 9 17l-5-5"}]],"cloud":[["path",{"d":"M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"}]],"cpu":[["rect",{"width":"16","height":"16","x":"4","y":"4","rx":"2"}],["rect",{"width":"6","height":"6","x":"9","y":"9","rx":"1"}],["path",{"d":"M15 2v2"}],["path",{"d":"M15 20v2"}],["path",{"d":"M2 15h2"}],["path",{"d":"M2 9h2"}],["path",{"d":"M20 15h2"}],["path",{"d":"M20 9h2"}],["path",{"d":"M9 2v2"}],["path",{"d":"M9 20v2"}]],"file-code":[["path",{"d":"M10 12.5 8 15l2 2.5"}],["path",{"d":"m14 12.5 2 2.5-2 2.5"}],["path",{"d":"M14 2v4a2 2 0 0 0 2 2h4"}],["path",{"d":"M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7z"}]],"info":[["circle",{"cx":"12","cy":"12","r":"10"}],["path",{"d":"M12 16v-4"}],["path",{"d":"M12 8h.01"}]],"list-checks":[["path",{"d":"m3 17 2 2 4-4"}],["path",{"d":"m3 7 2 2 4-4"}],["path",{"d":"M13 6h8"}],["path",{"d":"M13 12h8"}],["path",{"d":"M13 18h8"}]],"loader-circle":[["path",{"d":"M21 12a9 9 0 1 1-6.219-8.56"}]],"monitor":[["rect",{"width":"20","height":"14","x":"2","y":"3","rx":"2"}],["line",{"x1":"8","x2":"16","y1":"21","y2":"21"}],["line",{"x1":"12","x2":"12","y1":"17","y2":"21"}]],"moon":[["path",{"d":"M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"}]],"octagon-alert":[["path",{"d":"M12 16h.01"}],["path",{"d":"M12 8v4"}],["path",{"d":"M15.312 2a2 2 0 0 1 1.414.586l4.688 4.688A2 2 0 0 1 22 8.688v6.624a2 2 0 0 1-.586 1.414l-4.688 4.688a2 2 0 0 1-1.414.586H8.688a2 2 0 0 1-1.414-.586l-4.688-4.688A2 2 0 0 1 2 15.312V8.688a2 2 0 0 1 .586-1.414l4.688-4.688A2 2 0 0 1 8.688 2z"}]],"pause":[["rect",{"x":"14","y":"4","width":"4","height":"16","rx":"1"}],["rect",{"x":"6","y":"4","width":"4","height":"16","rx":"1"}]],"play":[["polygon",{"points":"6 3 20 12 6 21 6 3"}]],"rotate-ccw":[["path",{"d":"M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"}],["path",{"d":"M3 3v5h5"}]],"scan-line":[["path",{"d":"M3 7V5a2 2 0 0 1 2-2h2"}],["path",{"d":"M17 3h2a2 2 0 0 1 2 2v2"}],["path",{"d":"M21 17v2a2 2 0 0 1-2 2h-2"}],["path",{"d":"M7 21H5a2 2 0 0 1-2-2v-2"}],["path",{"d":"M7 12h10"}]],"server":[["rect",{"width":"20","height":"8","x":"2","y":"2","rx":"2","ry":"2"}],["rect",{"width":"20","height":"8","x":"2","y":"14","rx":"2","ry":"2"}],["line",{"x1":"6","x2":"6.01","y1":"6","y2":"6"}],["line",{"x1":"6","x2":"6.01","y1":"18","y2":"18"}]],"shield-alert":[["path",{"d":"M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"}],["path",{"d":"M12 8v4"}],["path",{"d":"M12 16h.01"}]],"shield-check":[["path",{"d":"M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"}],["path",{"d":"m9 12 2 2 4-4"}]],"shield-x":[["path",{"d":"M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"}],["path",{"d":"m14.5 9.5-5 5"}],["path",{"d":"m9.5 9.5 5 5"}]],"skip-forward":[["polygon",{"points":"5 4 15 12 5 20 5 4"}],["line",{"x1":"19","x2":"19","y1":"5","y2":"19"}]],"sun":[["circle",{"cx":"12","cy":"12","r":"4"}],["path",{"d":"M12 2v2"}],["path",{"d":"M12 20v2"}],["path",{"d":"m4.93 4.93 1.41 1.41"}],["path",{"d":"m17.66 17.66 1.41 1.41"}],["path",{"d":"M2 12h2"}],["path",{"d":"M20 12h2"}],["path",{"d":"m6.34 17.66-1.41 1.41"}],["path",{"d":"m19.07 4.93-1.41 1.41"}]],"triangle-alert":[["path",{"d":"m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"}],["path",{"d":"M12 9v4"}],["path",{"d":"M12 17h.01"}]]};
  function icon(name, extraClass) {
    const NS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("class", "icon" + (extraClass ? " " + extraClass : ""));
    for (const [tag, attrs] of ICONS[name] || []) {
      const shape = document.createElementNS(NS, tag);
      for (const [k, v] of Object.entries(attrs)) shape.setAttribute(k, v);
      svg.append(shape);
    }
    return svg;
  }
  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }

  /* ---------- What the flow shows ---------- */
  const EXAMPLES = [
    { url: "https://paypal-login-verify.xyz/account", label: "paypal-login-verify.xyz", hint: "phishing" },
    { url: "https://www.facebook.com/", label: "facebook.com", hint: "safe, list" },
    { url: "https://secure-account-update.com", label: "secure-account-update.com", hint: "suspicious" },
  ];

  const NODES = [
    { icon: "monitor", name: "Browser or extension", cap: "you enter a URL" },
    { icon: "file-code", name: "script.js", cap: "sends the request", mono: true },
    { icon: "cloud", name: "API on Render", cap: "receives it" },
    { icon: "server", name: "main.py", cap: "reads the request", mono: true },
    { icon: "list-checks", name: "rules.py", cap: "well-known list and warnings", mono: true },
    { icon: "scan-line", name: "features.py", cap: "17 numbers", mono: true },
    { icon: "cpu", name: "Model", cap: "phishing probability" },
    { icon: "shield-check", name: "Result on the page", cap: "verdict and reasons" },
  ];
  // Boxes 1-2 and 8 run in your browser, 3-7 on Render
  const ZONES = [
    { label: "Your browser", nodes: [0, 1] },
    { label: "On Render (the API)", nodes: [2, 3, 4, 5, 6], api: true },
    { label: "Back in your browser", nodes: [7] },
  ];

  const VERDICTS = {
    safe: { label: "Looks safe", icon: "shield-check" },
    suspicious: { label: "Suspicious", icon: "shield-alert" },
    likely_phishing: { label: "Likely phishing", icon: "shield-x" },
  };
  const SEVERITY_ICON = { high: "octagon-alert", medium: "triangle-alert", low: "info" };

  // Features shown at the features.py step (the other 11 are counted)
  const SHOWN_FEATURES = ["HostLength", "NoOfDigitsInHost", "NoOfHyphensInHost", "NoOfSubDomain",
                          "SuffixLegitimateProb", "DomainEntropy"];

  const EXAMPLE_WAIT_MS = 12000; // examples fall back to the saved answer after this
  const CUSTOM_WAIT_MS = 90000;  // any URL: the free API can take a minute to wake up

  const pct = (p) => Math.round(p * 100) + "%";
  const num = (v) => (Number.isInteger(v) ? String(v) : (Math.round(v * 100) / 100).toString());
  const points = (e) => (e > 0 ? "+" : e < 0 ? "−" : "") + Math.abs(Math.round(e * 100)) + " pts";
  const hostOf = (url) => { try { return new URL(/^[a-z]+:\/\//i.test(url) ? url : "http://" + url).hostname; } catch (e) { return url; } };

  /* ---------- The text and real data for each step ----------
     Each step has 3 short parts in simple English:
       does:  what the step does
       like:  a real-life example
       found: what it found for this URL (real data from the API answer)
     and rows: the raw data, shown under them. */
  function stepContent(i, d, meta) {
    const m = d.model;
    const wk = d.well_known;
    const reg = d.registered_domain || d.host;
    const rows = [];
    let title, does, like, found;
    switch (i) {
      case 0:
        title = "You pick a link";
        does = "You choose a link you are not sure about and ask LureLens to check it.";
        like = "Like showing a letter to a friend and asking: does this look real to you?";
        found = "You asked about " + d.url + ".";
        rows.push(["URL", d.url, "mono"]);
        break;
      case 1:
        title = "script.js sends the link";
        does = "It puts your link in a small message and sends it to the LureLens server.";
        like = "Like putting a letter in an envelope and posting it.";
        found = "It sent your link to " + (meta.api || "lurelens-api.onrender.com") + ".";
        rows.push(["Request", "POST /predict", "mono"]);
        rows.push(["Message", JSON.stringify({ url: d.url }), "mono"]);
        break;
      case 2:
        title = "The server gets the message";
        does = "A computer on the internet (Render) receives the message and starts the check.";
        like = "Like a post office that takes your letter and passes it to the right desk.";
        found = meta.live
          ? "The server answered in " + meta.ms + " milliseconds."
          : "This is a saved answer from the server, because it is asleep or you are offline.";
        rows.push(["Server", "FastAPI on Render (free plan)"]);
        rows.push(["Note", "After 15 quiet minutes the free server sleeps and takes about a minute to wake up."]);
        break;
      case 3:
        title = "main.py finds the website name";
        does = "It takes the website name out of the link, because that is the part the checks look at.";
        like = "Like reading only the sender's address on an envelope.";
        found = "The website name is " + d.host + "."
          + (d.registered_domain && d.registered_domain !== d.host ? " Its main domain is " + d.registered_domain + "." : "");
        rows.push(["Hostname", d.host, "mono"]);
        rows.push(["Registered domain", d.registered_domain || "none (no known ending)", d.registered_domain ? "mono" : ""]);
        break;
      case 4: {
        title = "rules.py checks the list and warning signs";
        does = "It looks for the site on a list of the 10,000 most visited websites, and looks for warning signs.";
        like = "Like a guard at the door with a list of known friends, who also watches for fake ID cards.";
        const n = d.warnings.length;
        const signs = n === 0 ? "no warning signs" : n === 1 ? "1 warning sign" : n + " warning signs";
        if (wk.listed && wk.covered && wk.used_for_verdict) {
          found = wk.domain + " is rank " + wk.rank + " on the list, so it is trusted. It found " + signs + ".";
        } else if (wk.listed && wk.covered) {
          found = wk.domain + " is rank " + wk.rank + " on the list, but it found " + signs + ", so the list is not trusted this time.";
        } else if (wk.listed) {
          found = wk.domain + " is on the list, but anyone can make a site there, so it does not count. It found " + signs + ".";
        } else {
          found = reg + " is not on the list. It found " + signs + ".";
        }
        rows.push(["Warnings", warningList(d.warnings)]);
        break;
      }
      case 5: {
        title = "features.py measures the name";
        does = "It measures the website name and turns it into 17 numbers, like its length and how many digits it has.";
        like = "Like a nurse writing down your height, weight and temperature before the doctor decides anything.";
        const byName = Object.fromEntries((m.contributions || []).map((c) => [c.feature, c]));
        const hasValues = SHOWN_FEATURES.every((f) => byName[f] && typeof byName[f].value === "number");
        if (hasValues) {
          const len = byName.HostLength, digits = byName.NoOfDigitsInHost.value, hyphens = byName.NoOfHyphensInHost.value;
          found = d.host + " is " + num(len.value) + " characters long (a typical site has about " + num(len.typical) + "), with "
            + num(digits) + (digits === 1 ? " digit" : " digits") + " and " + num(hyphens) + (hyphens === 1 ? " hyphen." : " hyphens.");
          SHOWN_FEATURES.forEach((f) => {
            const c = byName[f];
            let value = num(c.value) + "  (typical " + num(c.typical) + ")";
            if (f === "SuffixLegitimateProb") {
              const r = d.registered_domain || "";
              const ending = r.includes(".") ? r.slice(r.indexOf(".")) : "this ending";
              value = ending + ": " + pct(c.value) + " of training hosts were legitimate";
            }
            rows.push([c.label, value, "mono"]);
          });
          rows.push(["", "…and 11 more"]);
        } else {
          // an older API answer without values: show the biggest effects instead
          found = "It measured 17 numbers for " + d.host + ".";
          (m.contributions || []).slice(0, 5).forEach((c) => rows.push([c.label, points(c.effect), "mono"]));
        }
        break;
      }
      case 6: {
        title = "The model gives a score";
        does = "It looks at the 17 numbers and gives one score: how likely the site is phishing.";
        like = "Like a bank cashier who has seen thousands of fake notes and spots one from small details.";
        found = "It says " + pct(m.phishing_probability) + " chance of phishing, which counts as " + VERDICTS[m.band].label.toLowerCase() + ".";
        rows.push(["Phishing probability", pct(m.phishing_probability), "big"]);
        rows.push(["Bands", "below 30% safe · 30 to 70% suspicious · 70% and above likely phishing"]);
        const top = (m.contributions || [])[0];
        if (top) rows.push(["Biggest push", top.label + " " + points(top.effect), "mono"]);
        break;
      }
      default: {
        title = "The answer comes back";
        does = "The page shows the verdict, the reasons and any warnings.";
        like = "Like getting your letter back with a note on it: safe, be careful, or do not trust.";
        const v = VERDICTS[d.verdict];
        if (d.verdict_source === "well_known_list") {
          found = v.label + ": " + wk.domain + " is a well-known site, so the list decided. The model alone said " + pct(m.phishing_probability) + ".";
        } else {
          found = v.label + ": the model decided, with a " + pct(m.phishing_probability) + " chance of phishing.";
        }
        const verdict = el("span", "lf-verdict " + d.verdict);
        verdict.append(icon(v.icon), v.label);
        rows.push(["Verdict", verdict]);
        const reasons = d.verdict_source === "well_known_list"
          ? [wk.domain + " is one of the 10,000 most visited sites."]
          : m.reasons.slice(0, 3).map((r) => r.text);
        const ul = el("ul", "lf-reasons");
        reasons.forEach((r) => ul.append(el("li", "", r)));
        rows.push(["Top reasons", ul]);
      }
    }
    return { title, does, like, found, rows };
  }

  function warningList(warnings) {
    if (!warnings.length) return "None";
    const ul = el("ul", "lf-warnings");
    warnings.forEach((w) => {
      const li = el("li", w.severity);
      li.append(icon(SEVERITY_ICON[w.severity]), el("span", "", w.text));
      ul.append(li);
    });
    return ul;
  }

  /* ---------- The component: a guided reading mode ----------
     Start: the packet goes to a box, the box opens and its text lights up word by word
     (dim grey -> full white, at the chosen speed, a short pause after a full stop).
     When the text is fully lit, wait a moment, close the box and travel to the next one.
     Reduced motion: no moving packet and no word animation; the text shows at once. */
  /* The speed sets the reading and every part of a transition. A transition always runs in the
     same order with the same easing: the box closes -> the dot travels -> the next box opens ->
     the words start. The travel takes the same time for every distance.
       word:   ms per word (a full stop waits STOP_PAUSE word-times)
       wait:   all text lit -> wait, then move on (only when playing; not for Next/Previous/click)
       travel: the dot moving to the next box
       box:    a box opening or closing */
  const SPEEDS = {
    slow:   { label: "Slow",   word: 180, wait: 500, travel: 500, box: 300 },
    normal: { label: "Normal", word: 110, wait: 300, travel: 350, box: 200 },
    fast:   { label: "Fast",   word: 70,  wait: 150, travel: 250, box: 150 },
  };
  const STOP_PAUSE = 1.6;
  const EASE = "cubic-bezier(0.65, 0, 0.35, 1)";   // one easing for every part of a transition
  const easeJs = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2); // about the same curve

  function mount(root, opts) {
    if (!root) return;
    const apiBase = (opts && opts.apiBase) || null;
    const samples = window.LURELENS_FLOW_SAMPLES || {};
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
    const last = NODES.length - 1;
    const st = {
      data: null, meta: null, step: 0,
      playing: false,     // the tour runs on by itself (Start)
      reading: false,     // words are lighting up now
      word: 0,            // next word to light in this step
      words: [],          // the word spans of this step, in reading order
      traveling: false, target: null, timer: 0,
      seq: 0,             // every transition gets a number; a newer one cancels the older one
      readOnArrive: false, boxAnim: null, packetAnim: null, scrollRaf: 0,
      speed: "normal", request: 0, controller: null,
      userDriven: false,  // scroll the open box into view only after the user did something
    };

    /* --- build the DOM --- */
    root.replaceChildren();
    root.classList.add("lf");

    const top = el("div", "lf-top");
    const examples = el("div", "lf-examples");
    examples.append(el("span", "lf-caption", "Example"));
    const exButtons = EXAMPLES.map((ex) => {
      const b = el("button", "lf-ex");
      b.type = "button";
      b.setAttribute("aria-pressed", "false");
      b.append(el("span", "lf-ex-host", ex.label), el("span", "lf-ex-hint", ex.hint));
      b.addEventListener("click", () => runUrl(ex.url, true));
      examples.append(b);
      return b;
    });
    top.append(examples);

    if (apiBase) {
      const form = el("form", "lf-custom");
      form.autocomplete = "off";
      const label = el("label", "lf-sr", "Any URL to follow through the flow");
      label.htmlFor = "lfUrl";
      const input = el("input", "lf-input");
      input.id = "lfUrl";
      input.type = "text";
      input.spellcheck = false;
      input.placeholder = "or any URL: https://example.com/login";
      const go = el("button", "lf-btn", "Run");
      go.type = "submit";
      form.append(label, input, go);
      form.addEventListener("submit", (e) => { e.preventDefault(); if (input.value.trim()) runUrl(input.value.trim(), false); });
      top.append(form);
    }

    function button(cls, iconName, text) {
      const b = el("button", "lf-btn" + (cls ? " " + cls : ""));
      b.type = "button";
      if (iconName) b.append(icon(iconName));
      if (text) b.append(text);
      return b;
    }
    const controls = el("div", "lf-controls");
    const playBtn = button("lf-btn-primary");
    const prevBtn = button("", "skip-back", "Previous");
    const nextBtn = button("", "skip-forward", "Next step");
    const restartBtn = button("", "rotate-ccw", "Restart");
    controls.append(playBtn, prevBtn, nextBtn, restartBtn);

    // speed: Slow / Normal / Fast
    const speedGroup = el("div", "lf-speed");
    speedGroup.setAttribute("role", "group");
    speedGroup.setAttribute("aria-label", "Reading speed");
    const speedBtns = Object.keys(SPEEDS).map((key) => {
      const b = button("lf-speed-btn", null, SPEEDS[key].label);
      b.setAttribute("aria-pressed", String(key === st.speed));
      b.addEventListener("click", () => {
        st.speed = key;
        speedBtns.forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      });
      speedGroup.append(b);
      return b;
    });
    controls.append(speedGroup);
    top.append(controls);

    const status = el("p", "lf-status");
    status.setAttribute("role", "status");
    top.append(status);
    root.append(top);

    // big label above the diagram: "Step 5 of 8: rules.py" (the open box is read out by screen readers)
    const now = el("p", "lf-now");
    now.setAttribute("aria-hidden", "true");
    const nowCount = el("span", "lf-now-count");
    const nowName = el("span", "lf-now-name");
    now.append(nowCount, nowName);
    root.append(now);

    const diagram = el("div", "lf-diagram");
    const NS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("class", "lf-lines");
    svg.setAttribute("aria-hidden", "true");
    const segments = NODES.slice(1).map(() => {
      const line = document.createElementNS(NS, "line");
      svg.append(line);
      return line;
    });
    diagram.append(svg);

    const nodeEls = [];
    ZONES.forEach((zone) => {
      const z = el("div", "lf-zone" + (zone.api ? " lf-zone-api" : ""));
      z.append(el("p", "lf-zone-label", zone.label));
      const ol = el("ol", "lf-list");
      zone.nodes.forEach((i) => {
        const n = NODES[i];
        const li = el("li", "lf-node");
        const b = el("button", "lf-node-btn");
        b.type = "button";
        b.setAttribute("aria-label", "Step " + (i + 1) + ": " + n.name);
        const ic = el("span", "lf-icon");
        ic.append(icon(n.icon));
        const t = el("span", "lf-node-text");
        t.append(el("span", "lf-name" + (n.mono ? " mono" : ""), n.name), el("span", "lf-cap", n.cap));
        const check = el("span", "lf-check");
        check.append(icon("check"));
        b.append(ic, t, check);
        b.addEventListener("click", () => goTo(i, true));
        li.append(b);
        ol.append(li);
        nodeEls[i] = { li, btn: b, icon: ic };
      });
      z.append(ol);
      diagram.append(z);
    });

    // the packet: a glowing dot, with the hostname under it
    const packet = el("div", "lf-packet");
    packet.setAttribute("aria-hidden", "true");
    const packetIn = el("div", "lf-packet-in");
    const packetTag = el("span", "lf-tag mono");
    packetIn.append(el("span", "lf-dot"), packetTag);
    packet.append(packetIn);
    packet.hidden = true;
    diagram.append(packet);
    root.append(diagram);

    // the explanation: opens under the active box
    const panel = el("div", "lf-panel");
    panel.setAttribute("aria-live", "polite");
    // the wrapper is what opens and closes (its height), so the page below moves smoothly
    const wrap = el("div", "lf-panel-wrap");
    wrap.append(panel);

    /* --- geometry: lines between the icon centres --- */
    function center(i) {
      const r = nodeEls[i].icon.getBoundingClientRect();
      const d = diagram.getBoundingClientRect();
      return { x: r.left - d.left + r.width / 2, y: r.top - d.top + r.height / 2 };
    }
    function layoutLines() {
      const d = diagram.getBoundingClientRect();
      svg.setAttribute("width", d.width);
      svg.setAttribute("height", d.height);
      segments.forEach((line, k) => {
        const a = center(k), b = center(k + 1);
        line.setAttribute("x1", a.x); line.setAttribute("y1", a.y);
        line.setAttribute("x2", b.x); line.setAttribute("y2", b.y);
        line.classList.toggle("is-done", k < st.step);
      });
    }
    if (window.ResizeObserver) new ResizeObserver(layoutLines).observe(diagram);
    window.addEventListener("resize", layoutLines);

    /* --- the panel text: every word in its own span, so it can light up --- */
    function wordSpans(text, into) {
      text.split(/\s+/).filter(Boolean).forEach((w, k) => {
        if (k) into.append(" ");
        const span = el("span", "lf-w", w);
        into.append(span);
        st.words.push(span);
      });
    }
    function renderPanel(i) {
      const c = stepContent(i, st.data, st.meta);
      panel.replaceChildren();
      st.words = [];
      st.word = 0;
      const head = el("h3", "");
      wordSpans(c.title, head);
      panel.append(head);
      const parts = el("div", "lf-parts");
      [["What it does", c.does], ["Like in real life", c.like], ["What it found", c.found]].forEach(([k, v], n) => {
        const part = el("div", "lf-part" + (n === 2 ? " lf-part-found" : ""));
        const text = el("p", "lf-part-text");
        wordSpans(v, text);
        part.append(el("p", "lf-part-label", k), text);
        parts.append(part);
      });
      const dl = el("dl", "lf-data");
      c.rows.forEach(([k, v, kind]) => {
        const row = el("div", "lf-row" + (kind === "big" ? " lf-row-big" : ""));
        const dd = el("dd", kind === "mono" || kind === "big" ? "mono" : "");
        if (typeof v === "string") dd.textContent = v; else dd.append(v);
        row.append(el("dt", "", k), dd);
        dl.append(row);
      });
      const body = el("div", "lf-panel-body");
      body.append(parts, dl);
      panel.append(body);
      if (reduce.matches) lightAll();
    }
    function lightAll() {
      st.words.forEach((w) => { w.classList.add("is-lit"); w.classList.remove("is-current"); });
      st.word = st.words.length;
    }
    // the current word gets the highlighter marker; it moves on with every word
    function markCurrent(w) {
      const prev = panel.querySelector(".lf-w.is-current");
      if (prev) prev.classList.remove("is-current");
      if (w) w.classList.add("is-current");
    }
    const fullyRead = () => st.word >= st.words.length;

    /* --- reading: light the next word, then wait --- */
    function readNext() {
      clearTimeout(st.timer);
      if (!st.reading) return;
      if (fullyRead()) { markCurrent(null); st.reading = false; afterRead(); updateButtons(); return; }
      const w = st.words[st.word++];
      w.classList.add("is-lit");
      markCurrent(w);
      const per = SPEEDS[st.speed].word;
      st.timer = setTimeout(readNext, /[.!?:]$/.test(w.textContent) ? per * STOP_PAUSE : per);
    }
    function startReading() {
      clearTimeout(st.timer);
      st.reading = true;
      if (reduce.matches) {
        // no word animation: show it all, and give the time it would take to read
        const time = st.words.length * SPEEDS[st.speed].word;
        lightAll();
        st.timer = setTimeout(() => { st.reading = false; afterRead(); updateButtons(); }, st.playing ? time : 0);
      } else {
        readNext();
      }
      updateButtons();
    }
    function afterRead() {
      phase("read-done", st.step);
      if (!st.playing) return;
      if (st.step >= last) { setPlaying(false); return; }
      st.timer = setTimeout(() => travelTo(st.step + 1, true), SPEEDS[st.speed].wait);
    }

    /* --- moving through the steps --- */
    const motion = () => !reduce.matches;
    // tells the browser test (and anyone listening) where a transition is
    function phase(name, i) {
      root.dispatchEvent(new CustomEvent("lf:phase", { detail: { phase: name, step: i, speed: st.speed, t: performance.now() } }));
    }
    // the big label shows where the packet is going
    function setNow(i) {
      nowCount.textContent = "Step " + (i + 1) + " of " + NODES.length + ": ";
      nowName.textContent = NODES[i].name;
      nowName.className = "lf-now-name" + (NODES[i].mono ? " mono" : "");
    }
    // the box the packet is at: highlight, check marks, the result box's verdict icon
    function setStep(i) {
      st.step = i;
      setNow(i);
      nodeEls.forEach((n, k) => {
        n.li.classList.toggle("is-done", k < i);
        n.li.classList.toggle("is-active", k === i);
        if (k === i) n.btn.setAttribute("aria-current", "step"); else n.btn.removeAttribute("aria-current");
      });
      const r = nodeEls[last];
      const v = VERDICTS[st.data.verdict];
      r.icon.className = "lf-icon" + (i === last ? " " + st.data.verdict : "");
      r.icon.replaceChildren(icon(i === last ? v.icon : NODES[last].icon));
      layoutLines();
    }

    // the box: its wrapper grows from 0 to the panel's height, or shrinks back to 0
    function fullHeight() {
      const old = wrap.style.height;
      wrap.style.height = "auto";
      const h = wrap.getBoundingClientRect().height;
      wrap.style.height = old;
      return h;
    }
    function animateBox(to) {
      const full = fullHeight() || 1;
      const from = wrap.getBoundingClientRect().height;   // also right in the middle of an animation
      if (st.boxAnim) st.boxAnim.cancel();
      wrap.classList.add("is-moving");
      wrap.style.height = to + "px";
      wrap.style.opacity = String(Math.min(1, to / full));
      if (!motion() || Math.abs(from - to) < 0.5) return Promise.resolve(true);
      st.boxAnim = wrap.animate(
        [{ height: from + "px", opacity: Math.min(1, from / full) }, { height: to + "px", opacity: Math.min(1, to / full) }],
        { duration: SPEEDS[st.speed].box, easing: EASE });
      return st.boxAnim.finished.then(() => true, () => false);
    }
    async function closeBox() {
      if (!wrap.isConnected) return true;
      const done = await animateBox(0);
      if (done) wrap.remove();
      return done;
    }
    async function openBox() {
      const done = await animateBox(fullHeight());
      if (done) { wrap.style.height = ""; wrap.style.opacity = ""; wrap.classList.remove("is-moving"); }
      return done;
    }
    // show a step at once, with no transition (first load)
    function showNow(i) {
      st.seq++;
      if (st.boxAnim) st.boxAnim.cancel();
      if (st.packetAnim) st.packetAnim.cancel();
      packet.hidden = true;
      st.traveling = false; st.target = null;
      renderPanel(i);
      wrap.style.height = ""; wrap.style.opacity = ""; wrap.classList.remove("is-moving");
      nodeEls[i].li.append(wrap);
      setStep(i);
    }

    // the dot: always the same time and easing, whatever the distance
    function packetPos() {
      const m = new DOMMatrixReadOnly(getComputedStyle(packet).transform);
      return { x: m.m41, y: m.m42 };
    }
    function movePacket(a, b) {
      if (st.packetAnim) st.packetAnim.cancel();
      const ta = "translate(" + a.x + "px," + a.y + "px)", tb = "translate(" + b.x + "px," + b.y + "px)";
      packet.hidden = false;
      packet.style.transform = tb;
      st.packetAnim = packet.animate([{ transform: ta }, { transform: tb }], { duration: SPEEDS[st.speed].travel, easing: EASE });
      return st.packetAnim.finished.then(() => true, () => false);
    }

    // keep the next box and its text in view: one smooth scroll while the dot travels and the box opens
    function scrollTarget(li) {
      const margin = parseFloat(getComputedStyle(li).scrollMarginTop) || 0;
      const r = li.getBoundingClientRect();
      const bottom = r.bottom + fullHeight();   // where the open box will end
      let dy = 0;
      if (r.top < margin) dy = r.top - margin;
      else if (bottom > innerHeight - 16) dy = Math.min(bottom - (innerHeight - 16), r.top - margin);
      return scrollY + dy;
    }
    function smoothScroll(toY, ms) {
      cancelAnimationFrame(st.scrollRaf);
      const fromY = scrollY;
      if (Math.abs(toY - fromY) < 1) return;
      const jump = (y) => {
        const max = document.documentElement.scrollHeight - innerHeight;
        window.scrollTo({ top: Math.max(0, Math.min(max, y)), behavior: "instant" });
      };
      if (!motion()) { jump(toY); return; }
      const t0 = performance.now();
      const frame = (now) => {
        const t = Math.min(1, (now - t0) / ms);
        jump(fromY + (toY - fromY) * easeJs(t));
        if (t < 1) st.scrollRaf = requestAnimationFrame(frame);
      };
      st.scrollRaf = requestAnimationFrame(frame);
    }
    // the reader scrolls by hand: stop helping
    ["wheel", "touchstart", "keydown"].forEach((type) =>
      window.addEventListener(type, () => cancelAnimationFrame(st.scrollRaf), { passive: true }));

    // one transition, always in this order: box closes -> dot travels -> next box opens -> words start
    async function travelTo(next, read) {
      if (!st.data || next < 0 || next > last) return;
      const token = ++st.seq;
      const live = () => token === st.seq;
      clearTimeout(st.timer);
      st.reading = false;
      markCurrent(null);
      st.traveling = true;
      st.target = next;
      st.readOnArrive = read;
      updateButtons();

      // 1. the open box closes
      phase("close", st.step);
      if (!(await closeBox()) || !live()) return;
      phase("closed", st.step);

      // 2. the dot travels
      const from = st.step;
      const start = packet.hidden ? center(from) : packetPos();   // a newer click starts where the dot is
      nodeEls.forEach((n, k) => { n.li.classList.remove("is-active"); n.li.classList.toggle("is-done", k < next); });
      setNow(next);
      renderPanel(next);
      wrap.classList.add("is-moving");
      wrap.style.height = "0px"; wrap.style.opacity = "0";
      nodeEls[next].li.append(wrap);              // still closed: nothing moves yet
      const sp = SPEEDS[st.speed];
      if (st.userDriven) smoothScroll(scrollTarget(nodeEls[next].li), sp.travel + sp.box);
      const end = center(next);
      phase("travel", next);
      if (motion() && (from !== next || !packet.hidden)) {
        if (!(await movePacket(start, end)) || !live()) return;
      }
      if (st.packetAnim) st.packetAnim.cancel();
      packet.hidden = true;

      // 3. the next box opens
      setStep(next);
      phase("open", next);
      if (!(await openBox()) || !live()) return;
      st.traveling = false;
      st.target = null;

      // 4. the words start
      phase("read", next);
      if (st.readOnArrive) startReading(); else updateButtons();
    }

    // jump to a step (a click on a box, Next, Previous): the same transition, without the wait
    function goTo(i, userAction) {
      if (!st.data || i < 0 || i > last) return;
      if (userAction) st.userDriven = true;
      travelTo(i, true);
    }
    function setPlaying(on) {
      st.playing = on;
      if (!on) clearTimeout(st.timer);
      updateButtons();
    }
    function pause() {
      setPlaying(false);
      st.reading = false;
      st.readOnArrive = false;   // a running transition still finishes, but the words wait
      clearTimeout(st.timer);
      updateButtons();
    }
    function start() {
      st.userDriven = true;
      setPlaying(true);
      if (st.traveling) { st.readOnArrive = true; updateButtons(); return; } // already on its way
      if (st.step >= last && fullyRead()) { travelTo(0, true); return; } // finished: start again
      if (fullyRead()) afterRead();                        // this step is read: move on
      else startReading();                                 // carry on reading where it stopped
    }
    function updateButtons() {
      const label = st.playing ? "Pause"
        : st.step === 0 && st.word === 0 ? "Start"
        : st.step >= last && fullyRead() && !st.traveling ? "Start again"
        : "Continue";
      playBtn.replaceChildren(icon(st.playing ? "pause" : "play"), label);
      playBtn.setAttribute("aria-pressed", String(st.playing));
      playBtn.disabled = !st.data;
      const target = st.traveling ? st.target : st.step;
      prevBtn.disabled = !st.data || target <= 0;
      nextBtn.disabled = !st.data || target >= last;
      restartBtn.disabled = !st.data;
    }

    playBtn.addEventListener("click", () => { if (!st.data) return; if (st.playing) pause(); else start(); });
    nextBtn.addEventListener("click", () => goTo((st.traveling ? st.target : st.step) + 1, true));
    prevBtn.addEventListener("click", () => goTo((st.traveling ? st.target : st.step) - 1, true));
    restartBtn.addEventListener("click", () => {
      if (!st.data) return;
      st.userDriven = true;
      setPlaying(true);
      goTo(0, true);
    });

    /* --- data: live API answer, or the saved sample --- */
    function useData(data, meta, autoStart) {
      pause();
      st.data = data;
      st.meta = meta;
      packetTag.textContent = data.host.length > 28 ? data.host.slice(0, 27) + "…" : data.host;
      exButtons.forEach((b, k) => b.setAttribute("aria-pressed", String(EXAMPLES[k].url === data.url)));
      showNow(0);
      if (autoStart) { setPlaying(true); startReading(); }
    }

    function setStatus(text) { status.textContent = text; }

    async function runUrl(url, isExample) {
      st.userDriven = true;
      const sample = samples[url];
      if (!apiBase) {
        useData(sample, { live: false }, true);
        setStatus("Offline copy: saved answers from the real API.");
        return;
      }
      const id = ++st.request;
      if (st.controller) st.controller.abort();
      const controller = new AbortController();
      st.controller = controller;
      const wait = isExample ? EXAMPLE_WAIT_MS : CUSTOM_WAIT_MS;
      const timer = setTimeout(() => controller.abort(), wait);
      const slow = setTimeout(() => { if (id === st.request) setStatus("Waking up the checker, this can take up to a minute…"); }, 4000);
      setStatus("Asking the live API…");
      const t0 = performance.now();
      let data = null;
      try {
        const res = await fetch(apiBase + "/predict", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url: url }), signal: controller.signal,
        });
        const body = await res.json().catch(() => null);
        if (res.ok && body) data = body;
        else if (body && typeof body.detail === "string" && res.status < 500) {
          clearTimeout(timer); clearTimeout(slow);
          if (id === st.request) setStatus(body.detail);
          return;
        }
      } catch (e) { /* asleep, offline or too slow: fall back below */ }
      clearTimeout(timer); clearTimeout(slow);
      if (id !== st.request) return; // a newer request started meanwhile
      if (data) {
        useData(data, { live: true, ms: Math.round(performance.now() - t0), api: hostOf(apiBase) }, true);
        setStatus("Live answer from the API.");
      } else if (sample) {
        useData(sample, { live: false }, true);
        setStatus("The API is asleep or offline, so this is a saved answer from it.");
      } else {
        setStatus("The checker is offline, try again soon. The examples still work with saved answers.");
      }
    }

    /* --- start: the first example's saved answer, waiting on step 1 for Start --- */
    const first = samples[EXAMPLES[0].url];
    if (first) {
      useData(first, { live: false }, false);
      setStatus(apiBase ? "Press Start, or pick an example to ask the live API." : "Offline copy: saved answers from the real API. Press Start.");
    }
    updateButtons();
  }

  window.LureLensFlow = { mount: mount, icon: icon, EXAMPLES: EXAMPLES };
})();
