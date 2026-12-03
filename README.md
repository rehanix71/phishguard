# LureLens

[![tests](https://github.com/rehanix71/phishguard/actions/workflows/tests.yml/badge.svg)](https://github.com/rehanix71/phishguard/actions/workflows/tests.yml)

A phishing URL checker. Paste a link and LureLens tells you whether it looks safe, suspicious or
likely phishing, how sure it is, and why.

**Author:** Muhammad Rehan

**Live:** https://checklure.vercel.app · **API:** https://lurelens-api.onrender.com
([interactive docs](https://lurelens-api.onrender.com/docs)) · **Chrome extension:** [`extension/`](#browser-extension)

<p>
  <img src="docs/screenshots/site.png" alt="LureLens website: a phishing link checked, with verdict, reasons and warnings" width="640">
  <img src="docs/screenshots/extension-popup.png" alt="LureLens Chrome extension popup checking a right-clicked link" width="240">
</p>

## How it works
- On the site, **How it works** is a guided reading mode: press Start and a dot carrying the URL
  moves from box to box (browser → script.js → API → main.py → rules.py → features.py → model →
  result). Each box opens and its simple explanation lights up word by word, with the real data for
  that URL. Start/Pause, Next step, Previous, Restart and a reading speed (Slow / Normal / Fast / Very fast).
- **[docs/flow.html](docs/flow.html)** is the same flow as one file that works offline: download it
  and double-click. It uses saved answers from the real API.
- Diagrams of the request, training and deploy flows, with the file behind every step:
  **[FLOW.md](FLOW.md)**.

1. **Model (hostname only).** A gradient boosting model reads 17 features of the hostname (length,
   digits, hyphens, the domain ending, how random the name looks, ...) and returns a phishing
   probability. The hostname is split with the Public Suffix List (tldextract, offline).
2. **Rules (whole URL).** Fixed checks add warnings: brand names on the wrong domain, look-alike
   spellings, IP addresses, punycode, link shorteners, redirects, risky downloads and more. They never
   change the model's probability.
3. **Well-known list.** Registered domains in the Tranco top 10,000 count as safe, except
   subdomains on shared hosting (e.g. `name.weebly.com`), user-content pages (e.g. Google Forms), or
   links with a serious warning, a shortener or a redirect.

The verdict bands are: below 0.30 *safe*, 0.30 to 0.70 *suspicious*, 0.70 and above *likely phishing*.
Every result says whether the model or the well-known list decided.

## Browser extension
A browser extension for **Chrome and Firefox** (Manifest V3) in [`extension/`](extension/). It is not
in the Chrome Web Store or on Firefox Add-ons yet; you load it yourself (free).

- **Popup:** click the LureLens icon to see the current page's address, then **Check**. It shows the
  verdict, the probability, who decided, the top 3 reasons and any warnings.
- **Right-click:** on any link choose **Check this link with LureLens**; the popup opens and checks it.
- The address is only sent to the API when you click Check or choose the menu item.

| Permission | Why it is needed |
|---|---|
| `activeTab` | Read the address of the tab you are on, only after you click the LureLens icon |
| `contextMenus` | Add the "Check this link with LureLens" item to the right-click menu |
| `storage` | Pass the right-clicked link to the popup (session memory, cleared when Chrome closes) and remember light/dark mode |

No host permissions: the extension cannot read your pages. It calls the API at
`https://lurelens-api.onrender.com`, which allows `chrome-extension://` and `moz-extension://`
origins (CORS). For Firefox the manifest declares its data use as **browsing activity**, because
the address you check is sent to the API.
Fonts and the Lucide icons are bundled, because extensions may not load code from the web.

**Load it in Chrome** (121 or newer):
1. Open `chrome://extensions`.
2. Turn on **Developer mode** (top right).
3. Click **Load unpacked** and choose the `extension/` folder of this repo.
4. Pin LureLens from the puzzle-piece menu so its icon stays in the toolbar.

After changing the files, click the reload arrow on its card in `chrome://extensions`.

**Load it in Firefox** (140 or newer):
1. Open `about:debugging#/runtime/this-firefox`.
2. Click **Load Temporary Add-on…** and choose `extension/manifest.json`.
3. Pin LureLens from the puzzle-piece (Extensions) menu in the toolbar.

A temporary add-on is removed when Firefox closes; load it again next time. (A permanent install
needs a free signature from addons.mozilla.org, not set up yet.) After changing the files, click
**Reload** on its card in `about:debugging`.

The manifest works in both: Chrome uses `background.service_worker`, Firefox uses
`background.scripts`, and `browser_specific_settings.gecko` holds the Firefox id
(`lurelens@rehanix71`) and data notice.

## Results (test set, phishing class)
Test set: 65,507 hostnames from registered domains the model never saw during training
(split grouped by registered domain, 60/10/30). **These are test-set numbers, not real-world accuracy.**

| Metric | Value |
|---|---|
| F1 | 0.811 |
| PR-AUC | 0.901 |
| Precision | 0.950 |
| Recall | 0.708 |
| Expected calibration error | 0.006 |
| Model file | 0.38 MB |

| Band | Share of test hosts | Really phishing |
|---|---|---|
| Safe | 65.1% | 13.6% |
| Suspicious | 8.6% | 41.6% |
| Likely phishing | 26.4% | 98.0% |

**Data:** the PhiUSIIL dataset has 235,795 URLs. Duplicates and hosts that appear with both labels
are removed, and each hostname is used once.

**Compared with the previous hostname model:** false alarms went from 6,008 to 940 and F1 from
0.748 to 0.811. Each model was scored on its own test set of 65,507 hostnames; the newer test set
holds only domains the model never saw, which is harder, so the two are not a perfect comparison.

## Limits
- The model only sees the hostname: a phishing page on a normal-looking or hacked domain looks safe.
  About 3 in 10 phishing hosts in the test set were missed.
- In PhiUSIIL every legitimate URL is `https://www.name.tld` with no path. An earlier model that read
  the full URL scored F1 0.996 on the test set but called `github.com` phishing, so LureLens uses the
  hostname only.
- Some dataset labels are wrong (a few big sites are labelled phishing). The well-known list
  corrects such cases.
- The well-known list is a snapshot (Tranco list N2V3W, 1 December 2026).
- Not a security product: use it as a second opinion.

## Run locally
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r app/requirements.txt

# API -> http://127.0.0.1:8000/docs
uvicorn main:app --app-dir app --reload --port 8000
```
Open `docs/index.html` with VS Code Live Server. On localhost the page calls the API on port 8000;
the live site calls the API on Render.

## Deploy
The API runs on Render's free plan (Python web service, settings in `render.yaml`) and the site on
Vercel (Hobby, free). Both redeploy on every push to `main`. The free API sleeps after 15 idle
minutes, so the first check after a quiet period takes about a minute. A free cron-job.org ping to
`/health` every 10 minutes keeps it awake (see DEPLOY.md). Step-by-step: [DEPLOY.md](DEPLOY.md).

## Requirements files
| File | For |
|---|---|
| `app/requirements.txt` | Running the API |
| `app/requirements-dev.txt` | Running the tests (adds pytest and httpx2) |
| `app/requirements-train.txt` | Retraining the model (adds pandas and ucimlrepo) |

**Tests** (also run on every push and pull request by GitHub Actions, `.github/workflows/tests.yml`):
```bash
pip install -r app/requirements-dev.txt
cd app && python -m pytest
```

**Retrain:** `pip install -r app/requirements-train.txt`, then `python app/train_url_model.py`.
The first run downloads the dataset with `ucimlrepo` (UCI id 967) into `app/data/` (not committed).

## Project structure
```
app/            FastAPI API, features, rules, training, tests, saved model and lists
docs/           Website (HTML, CSS, JavaScript); flow.js/flow.css: animated "How it works";
                flow.html: offline copy; docs/screenshots/ for this README
tools/          build_flow.py: makes docs/flow-samples.js and docs/flow.html
extension/      Browser extension for Chrome and Firefox (Manifest V3)
.github/        GitHub Actions: runs the tests on every push and pull request
render.yaml     Render settings for the API (free plan)
DEPLOY.md       How to deploy (Render + Vercel, free tiers)
FLOW.md         Diagrams: request flow, training flow, deploy flow
```

## Credits
- **Dataset:** PhiUSIIL Phishing URL Dataset by A. Prasad and S. Chandra, UCI Machine Learning
  Repository (id 967), licensed under CC BY 4.0.
  https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset
  Paper: A. Prasad and S. Chandra, "PhiUSIIL: A diverse security profile empowered phishing URL
  detection framework based on similarity index and incremental learning," *Computers & Security*,
  vol. 136, 103545, 2024. doi:10.1016/j.cose.2023.103545
- **Well-known domains:** Tranco list (https://tranco-list.eu), list id N2V3W.

Builds on a university group project on PhiUSIIL phishing detection.
