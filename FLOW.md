# How LureLens works

Three diagrams: what happens when you check a link, how the model was trained, and how the
project gets online. GitHub shows the diagrams directly. In VS Code, install the free extension
**Markdown Preview Mermaid Support** and open the preview (`Ctrl+Shift+V`).

- [The animated flow on the site](#the-animated-flow-on-the-site)
- [1. Request flow: checking a link](#1-request-flow-checking-a-link)
- [2. Training flow: building the model](#2-training-flow-building-the-model)
- [3. Deploy flow: from a push to the live site](#3-deploy-flow-from-a-push-to-the-live-site)

## The animated flow on the site

The "How it works" section of the website shows the request flow (diagram 1 below) as an
guided reading mode. Press **Start**: a small glowing dot, with the hostname under it, moves along
the line to the first box. That box is highlighted (thick border, bigger bold icon and title) and
all other boxes fade to 40%; finished steps get a check mark. A big label above the diagram says
where the dot is going, e.g. "Step 5 of 8: rules.py".

The box opens and its explanation appears right under it. The words start dim grey and turn full
white (black in light mode) one by one, like reading a book. The current word is shown in an amber
accent with a soft highlighter marker behind it, and the active box's border and the moving dot use
the same accent, so the eye follows one colour. This accent (`--guide`, `--guide-mark` in
`style.css`) is used only here, never for verdicts. There is a short pause after a full stop. When
all the text is lit, it waits a moment, then moves on (see Speeds and transitions below). This
repeats until the result is shown.

### Speeds and transitions

Every move from one box to the next looks the same, always in this order: **the box closes → the
dot travels → the next box opens → the words start**. Every part uses the same easing, the dot's
travel takes the same time however far apart the boxes are, and every box opens and closes the same
way. The speed you pick sets the reading and the transition:

| Speed | Per word | Wait after the last word | Dot travel | Box open / close |
|---|---|---|---|---|
| Slow | 180 ms | 0.5 s | 0.5 s | 0.3 s |
| Normal (default) | 110 ms | 0.3 s | 0.35 s | 0.2 s |
| Fast | 70 ms | 0.15 s | 0.25 s | 0.15 s |

The pause after a full stop is 1.6 word-times, so it also follows the speed. Next step, Previous
and clicking a box use the same transition, just without the wait.

No jumps: a box opens and closes by growing or shrinking its height (`.lf-panel-wrap`), so the
boxes below slide instead of jumping. While the dot travels and the box opens, the page scrolls
smoothly (one eased scroll) so the active box and its text stay in view; if you scroll yourself,
it stops helping. flow.js sends an `lf:phase` event at each part of a transition (close, closed,
travel, open, read, read-done); the browser test uses it to time every transition.

The explanation has 3 parts in very simple English: **what it does**, **like in real life** (an
everyday comparison) and **what it found** for this URL (real data). The raw data sits next to them
(under them on phones).

| Box | Like in real life | What it found (real data) |
|---|---|---|
| 1. Browser or extension | Showing a letter to a friend and asking if it looks real | The URL you entered |
| 2. script.js | Putting a letter in an envelope and posting it | Where it sent the link, and the JSON message |
| 3. API on Render | A post office passing your letter to the right desk | How long the answer took, or that it is a saved answer |
| 4. main.py | Reading only the sender's address on the envelope | The hostname and the main (registered) domain |
| 5. rules.py | A guard at the door with a list of known friends, who also watches for fake ID cards | E.g. "facebook.com is rank 4 on the list, so it is trusted", and every warning |
| 6. features.py | A nurse writing down height, weight and temperature before the doctor decides | Length, digits and hyphens of the hostname, plus 6 of the 17 values next to their typical value |
| 7. Model | A bank cashier who spots a fake note from small details | The phishing probability, e.g. "99%", its band and the feature that pushed it most |
| 8. Result | Getting your letter back with a note: safe, be careful, or do not trust | The verdict (icon, label, colour), who decided (list or model) and the top 3 reasons |

- **Examples:** `paypal-login-verify.xyz` (likely phishing, model), `facebook.com` (safe, decided
  by the list) and `secure-account-update.com` (suspicious, 40%). There is also a box for any URL.
- **Data:** the flow asks the live API. If the API is asleep or offline (an example waits 12
  seconds, any other URL up to 90), the examples use saved answers from `docs/flow-samples.js`.
- **Controls:** Start / Pause (then Continue, and Start again at the end), Next step, Previous,
  Restart, and a speed: Slow, Normal (the default) or Fast (timings in the table above). Clicking
  any box jumps there and reads its text; Next step and Previous do the same.
- **Reduced motion:** if your system asks for less motion, the dot does not move and there is no
  word animation: boxes open and close at once and all the text is shown. Start still moves on by itself,
  after the time the text would take to read.
- **Screen sizes:** the same on every screen: one column of boxes (up to 860px wide), and the
  explanation opens under the active box. The step label stays in view while you scroll.
- **Offline copy:** `docs/flow.html` is one file with everything inside (fonts, styles, script,
  saved answers). Double-click it, no internet needed.

| File | What it does |
|---|---|
| `docs/flow.js` | Builds the boxes, lines, dot, panel and controls; asks the API; falls back to the saved answers |
| `docs/flow.css` | The look, with the site's colour, font and spacing tokens |
| `docs/flow-samples.js` | Saved API answers for the 3 examples (generated) |
| `docs/flow.html` | The offline single-file copy (generated) |
| `tools/build_flow.py` | Makes the two generated files by calling the real API code. Run it after changing flow.js, flow.css, the model or the rules: `app/.venv/bin/python tools/build_flow.py` |
| `app/tests/test_flow_files.py` | Fails if the generated files are out of date or the examples no longer give phishing / safe-by-list / suspicious |

The feature values come from the API: each item in `model.contributions` has `value` (this URL)
and `typical` (the training median).

## 1. Request flow: checking a link

```mermaid
flowchart TD
    A["You enter a URL<br/>website or extension"] --> B["script.js / popup.js<br/>POST /predict"]
    B --> C

    subgraph API["API on Render (lurelens-api.onrender.com)"]
        C["main.py<br/>find the hostname"] --> D["rules.py<br/>well-known list + warnings"]
        D --> E["features.py<br/>17 numbers from the hostname"]
        E --> F["model<br/>phishing probability"]
        F --> G{"Well-known site<br/>and no blocking warning?"}
        G -- yes --> H["verdict: safe<br/>decided by the list"]
        G -- no --> I["verdict from the probability<br/>below 30% safe, 30-70% suspicious,<br/>70% and above likely phishing"]
    end

    H --> J["JSON answer: verdict, probability,<br/>top 3 reasons, warnings, chart data"]
    I --> J
    J --> K["Shown on the page<br/>result card or extension popup"]
```

| Step | What happens | File |
|---|---|---|
| You enter a URL | You paste a link on the website, or use the extension: the popup shows the current tab's address, or you right-click a link and choose "Check this link with LureLens". | `docs/index.html`, `extension/popup.html`, `extension/background.js` |
| Send it to the API | The page sends one request, `POST /predict` with `{"url": ...}`. On localhost it goes to `http://localhost:8000`, everywhere else to Render. If the free API is asleep, the page says "Waking up the checker..." and waits up to 90 seconds. | `docs/script.js`, `extension/popup.js` |
| main.py receives it | FastAPI checks the request (CORS: only the LureLens site, localhost and the extension may call it from a browser), finds the hostname, and returns an error if there is none. Then it runs the next steps. | `app/main.py` |
| rules.py checks the whole URL | 1. Is the registered domain in the Tranco top 10,000 (the well-known list)? Shared hosting such as `name.weebly.com` does not count. 2. Warnings: brand names on the wrong domain, look-alike spellings, IP addresses, punycode, shorteners, redirects to another site, risky downloads and more. Warnings never change the model's probability. | `app/rules.py`, `app/model/well_known_top10k.csv`, `app/model/shared_hosting.json` |
| features.py measures the hostname | The hostname is split with the Public Suffix List (subdomain, name, ending) and turned into 17 numbers: length, digits, hyphens, subdomain levels, how often the ending was legitimate in training, how random the name looks, and more. | `app/features.py`, `app/model/url_stats.json` |
| The model scores it | A gradient boosting model turns the 17 numbers into a phishing probability. It only sees the hostname, never the page. | `app/model/lurelens_model.joblib` (loaded by `app/main.py`) |
| Verdict and reasons | If the site is well known and no high warning, shortener or redirect blocks it, the verdict is "safe" from the list. Otherwise the probability decides the band. The top 3 reasons and the chart data come from a "what-if" test: each feature is swapped for its typical value to see how much the score moves. | `app/main.py` |
| Shown on the page | The verdict (icon, label and colour), the probability, who decided, the top reasons and any warnings. On the website, "Show details" opens the chart. API text is inserted as plain text, never as HTML. | `docs/script.js`, `extension/popup.js` |

## 2. Training flow: building the model

```mermaid
flowchart TD
    A["PhiUSIIL dataset<br/>235,795 URLs (UCI id 967)"] --> B["Clean<br/>drop duplicate URLs and identical rows"]
    B --> C["One row per hostname<br/>drop hosts with both labels"]
    C --> D["Split by registered domain<br/>60% train, 10% validation, 30% test"]
    D --> E["Statistics from training only<br/>ending and letter frequencies"]
    E --> F["features.py<br/>17 numbers per hostname"]
    F --> G["Train 2 candidates<br/>random forest, gradient boosting"]
    G --> H["Choose on validation<br/>PR-AUC and file size"]
    H --> I["Calibration check on validation<br/>none, sigmoid or isotonic"]
    I --> J["Test once on unseen domains<br/>F1 0.811, PR-AUC 0.901"]
    J --> K["Save<br/>lurelens_model.joblib, url_stats.json, metrics.json"]

    T["Tranco top 1M list"] --> L["build_lists.py"]
    A --> L
    L --> M["well_known_top10k.csv<br/>shared_hosting.json"]
```

| Step | What happens | File |
|---|---|---|
| Dataset | The PhiUSIIL Phishing URL Dataset (A. Prasad and S. Chandra, CC BY 4.0) is downloaded once with `ucimlrepo` and kept in `app/data/` (not in git). | `app/dataset.py` |
| Clean | Duplicate URLs and rows with identical numbers are removed. | `app/train_url_model.py` (step 1) |
| One row per hostname | The hostname is taken from each URL; hosts labelled both phishing and legitimate are dropped; each hostname is kept once. | `app/train_url_model.py` (step 2), `app/features.py` |
| Split by registered domain | `StratifiedGroupKFold` keeps every registered domain in one part only, so the test set has only domains the model never saw. | `app/train_url_model.py` (step 3) |
| Statistics | How often each ending (`.com`, `.xyz`, ...) was legitimate, and letter frequencies, computed from the training part only. | `app/train_url_model.py` (step 4) → `app/model/url_stats.json` |
| Features | The same 17 features the API uses. | `app/features.py` |
| Train and choose | A random forest and a gradient boosting model are trained; the better one on validation PR-AUC, also small enough, wins (gradient boosting, 0.38 MB). | `app/train_url_model.py` (step 5) |
| Calibration | Compares no calibration, sigmoid and isotonic with 5-fold Brier score on the validation part. Result: none needed. | `app/train_url_model.py` (step 6) |
| Test once | Metrics on 65,507 test hostnames from unseen domains. These are test numbers, not real-world accuracy (see the README for the limits). | `app/train_url_model.py` (step 7) → `app/model/metrics.json` |
| Save | The model, the statistics, the typical value of each feature (for the reasons) and the band limits. | `app/train_url_model.py` (step 8) → `app/model/lurelens_model.joblib` |
| Lists (separate) | The well-known list (Tranco top 10,000, public suffixes skipped) and the shared-hosting list. These lists are not used to train or test the model. | `app/build_lists.py` |

Run it: `pip install -r app/requirements-train.txt`, then `python app/train_url_model.py`.

## 3. Deploy flow: from a push to the live site

```mermaid
flowchart TD
    P["git push to main<br/>on GitHub"] --> GA["GitHub Actions<br/>runs the API tests"]
    P --> R["Render<br/>rebuilds the API (only if app/ changed)"]
    P --> V["Vercel<br/>publishes docs/"]

    GA --> BADGE["tests badge<br/>in README"]
    R --> API["lurelens-api.onrender.com"]
    V --> SITE["checklure.vercel.app"]

    EXT["extension/ folder<br/>Load unpacked (Chrome)<br/>Load Temporary Add-on (Firefox)"] --> API
    SITE --> API
    CRON["cron-job.org<br/>GET /health every 10 minutes"] -.-> API
```

| Step | What happens | File / place |
|---|---|---|
| Push | You push to `main` on GitHub (`rehanix71/phishguard`). All three services watch the repo. | GitHub |
| GitHub Actions | Installs Python 3.12 and `requirements-dev.txt`, runs `pytest` in `app/`. The badge at the top of the README shows passing or failing. | `.github/workflows/tests.yml` |
| Render (API) | Rebuilds when something in `app/` changed: `pip install -r requirements.txt`, then `uvicorn main:app --port $PORT`, checks `/health`. Free plan: sleeps after 15 idle minutes. | `render.yaml` |
| Vercel (website) | Publishes the `docs/` folder as it is (no build step) on every push. | Vercel project `checklure` |
| Extension | Not deployed by a push. You load the `extension/` folder into Chrome or Firefox yourself, and reload it after changes. It calls the live API. | `extension/`, README "Browser extension" |
| Keep-awake ping (optional) | cron-job.org calls `/health` every 10 minutes so the free API does not fall asleep. | DEPLOY.md, step A4 |

Note: Render and Vercel do not wait for the tests. A push with failing tests still deploys. (Render
can wait for GitHub checks with `autoDeployTrigger: checksPass` in `render.yaml`.)
