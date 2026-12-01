# PhishGuard — Deployment Guide

Two parts:

- **Backend (the model API)** → Hugging Face Spaces (free, runs Docker).
- **Frontend (the website)** → GitHub Pages (free, static hosting).

The website calls the API, so deploy the **backend first**, then put its URL
into the frontend.

```
Browser ──► GitHub Pages (docs/)  ──fetch──►  Hugging Face Space (app/)  ──►  Random Forest model
```

> Note: the trained model `app/model/phishguard_rf.joblib` is about **61 MB**.
> GitHub warns above 50 MB, and Hugging Face needs **Git LFS** for it (below).

---

## Part A — Backend on Hugging Face Spaces

### A1. Create the Space
1. Sign in at <https://huggingface.co> and open <https://huggingface.co/new-space>.
2. Owner: your account. Space name: `phishguard` (any name is fine).
3. **Space SDK: Docker** → template **Blank**.
4. Visibility: **Public**. Click **Create Space**.

### A2. Add a Space header to a README
Hugging Face reads settings from the top of `README.md`. Create a file named
`README.md` with this header (the `app_port` must be 7860, same as our Dockerfile):

```markdown
---
title: PhishGuard API
emoji: 🛡️
colorFrom: blue
colorTo: red
sdk: docker
app_port: 7860
pinned: false
---

# PhishGuard API
Research demo: phishing URL detection (hostname-only Random Forest) trained on
the PhiUSIIL dataset. POST /predict with {"url": "..."}.
```

### A3. Enable Git LFS for the model (because of the 61 MB file)
On your computer:

```bash
# one-time install (Ubuntu/Debian)
sudo apt-get install git-lfs
git lfs install
```

### A4. Push the app/ folder to the Space
The Space is a git repo. We push **only the backend files**, with the model
tracked by LFS.

```bash
# 1. Clone the empty Space (use your own name)
git clone https://huggingface.co/spaces/<your-hf-username>/phishguard
cd phishguard

# 2. Copy the backend files from the project into the Space folder
cp /media/r7/R/project/Phishing/app/Dockerfile .
cp /media/r7/R/project/Phishing/app/requirements.txt .
cp /media/r7/R/project/Phishing/app/features.py .
cp /media/r7/R/project/Phishing/app/main.py .
mkdir -p model
cp /media/r7/R/project/Phishing/app/model/phishguard_rf.joblib model/
cp /media/r7/R/project/Phishing/app/model/url_stats.json      model/
cp /media/r7/R/project/Phishing/app/model/metrics.json        model/
# add the README.md header from step A2 into this folder too

# 3. Track the big model file with LFS
git lfs track "*.joblib"
git add .gitattributes

# 4. Commit and push
git add .
git commit -m "PhishGuard API: Docker + hostname-only model"
git push
```

When asked for a password, use a **Hugging Face access token** (write):
Settings → Access Tokens → New token → role **write**.

### A5. Wait for the build
On the Space page, open the **Logs** tab. Docker builds (2–4 min). When it says
the server is running, your API base URL is:

```
https://<your-hf-username>-phishguard.hf.space
```

Test it (replace the URL):

```bash
curl https://<your-hf-username>-phishguard.hf.space/health
curl -X POST https://<your-hf-username>-phishguard.hf.space/predict \
     -H "Content-Type: application/json" -d '{"url":"https://github.com"}'
```

### A6. (Optional) Lock CORS to your website only
By default any site may call the API. To allow only your GitHub Pages site:
Space → **Settings** → **Variables and secrets** → add a variable:

```
ALLOWED_ORIGINS = https://<your-github-username>.github.io
```

The Space restarts and now rejects calls from other sites.

> Free Spaces **sleep** after ~48h of no use and take a few seconds to wake on
> the first request. That is normal for a demo.

---

## Part B — Frontend on GitHub Pages

### B1. Point the website at your API
Edit `docs/script.js`, near the top, and set `API_URL` to your Space URL:

```js
const CONFIG = {
  API_URL: "https://<your-hf-username>-phishguard.hf.space",
};
```

### B2. Push the project to GitHub
```bash
cd /media/r7/R/project/Phishing
git init                      # if not already a git repo
git add .
git commit -m "PhishGuard site + model"
git branch -M main
git remote add origin https://github.com/<your-github-username>/<repo>.git
git push -u origin main
```

`PROGRESS.md`, `app/.venv/` and `Dataset/*.csv` are in `.gitignore`, so they are
**not** pushed. The 61 MB model in `app/model/` is pushed to GitHub as a normal
file (GitHub shows a warning but accepts it); the website itself does not need it.

### B3. Turn on GitHub Pages
1. GitHub repo → **Settings** → **Pages**.
2. **Source:** Deploy from a branch.
3. **Branch:** `main`, **Folder:** `/docs`. Save.
4. After a minute your site is at:

```
https://<your-github-username>.github.io/<repo>/
```

### B4. Test end to end
1. Open the site, go to the **Demo** section.
2. Type a URL and press **Check** (or click an example chip).
3. You should see the label, the confidence bar and the top reasons.

If the demo shows a red "Could not reach the API" message:
- Check `API_URL` in `docs/script.js` (no trailing slash).
- Open `https://<your-hf-username>-phishguard.hf.space/health` in the browser —
  if it loads, the API is up. If it is sleeping, wait a few seconds and retry.
- If you set `ALLOWED_ORIGINS`, make sure it exactly matches your Pages URL
  origin (scheme + host, no path).

---

## Quick checklist
- [ ] Space created with **sdk: docker**, `app_port: 7860`
- [ ] `*.joblib` tracked by **Git LFS**, backend files pushed
- [ ] `/health` and `/predict` work on the Space URL
- [ ] `CONFIG.API_URL` in `docs/script.js` = Space URL
- [ ] GitHub Pages serving `/docs` on `main`
- [ ] Demo works on the live site
- [ ] (optional) `ALLOWED_ORIGINS` set to the Pages URL

## Updating later
- **New model / code:** re-copy the files into the Space repo and `git push`
  (re-run `git lfs track "*.joblib"` only if `.gitattributes` is missing).
- **Website change:** push to `main`; Pages redeploys automatically.
