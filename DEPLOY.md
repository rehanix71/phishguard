# Deploying LureLens (free tiers only)

| Part | Host | Address |
|---|---|---|
| API (`app/`) | Render, free web service (Python, no Docker) | https://lurelens-api.onrender.com |
| Website (`docs/`) | Vercel, Hobby (free) plan | https://checklure.vercel.app |

```
Browser ──► Vercel (docs/) ──fetch /predict──► Render (app/, uvicorn on $PORT)
```

Both deploy straight from the GitHub repo `rehanix71/phishguard` and update themselves on every
push to `main`. Deploy the API first, then the website.

## Part A: API on Render

The settings live in `render.yaml` (repo root): free plan, root directory `app`, build
`pip install -r requirements.txt`, start `uvicorn main:app --host 0.0.0.0 --port $PORT`, health
check `/health`, Python 3.12.3 (the version the model was trained with).

### A1. Create the service (browser, once)
1. Open https://dashboard.render.com and sign up / sign in with **GitHub** (account `rehanix71`).
2. Click **New +** (top right) → **Blueprint**.
3. Under **Connect a repository**, click **GitHub** / **Configure account** if the repo is not
   listed, choose **Only select repositories → phishguard**, and save.
4. Click **Connect** next to `rehanix71/phishguard`.
5. Fill in:
   - **Blueprint Name:** `lurelens`
   - **Branch:** `main`
   - **Blueprint Path:** leave `render.yaml`
6. Render lists one service: **lurelens-api**, web service, **Free**. Check that it says Free,
   then click **Deploy Blueprint** (or **Apply**).
7. Open the **lurelens-api** service. The first build takes about 3 to 5 minutes; watch it under
   **Logs** until you see `Your service is live`.

### A2. Check it
- https://lurelens-api.onrender.com/health shows `{"status":"ok"}`
- https://lurelens-api.onrender.com/docs opens the test page

If Render shows a different address at the top of the service page (for example
`lurelens-api-xxxx.onrender.com` because the name was taken), tell me: it has to be changed in
`docs/script.js` and the docs.

### A3. Good to know (free plan)
- The service **sleeps after 15 minutes** without traffic. The next check wakes it, which takes
  **about a minute**; the website shows "Waking up the checker..." while it waits.
- 750 free instance hours per month (sleeping time does not count). One service fits easily.
- Every push to `main` that changes something in `app/` deploys the API again. Changes only in
  `docs/` do not rebuild the API.

## Part B: Website on Vercel

### B1. Import the GitHub repo (browser, once)
1. Open https://vercel.com/signup, choose **Hobby**, and **Continue with GitHub** (account
   `rehanix71`).
2. On the dashboard click **Add New… → Project**.
3. Under **Import Git Repository**, click **Install** / **Adjust GitHub App Permissions** if the
   repo is not listed, choose **Only select repositories → phishguard**, and save.
4. Click **Import** next to `rehanix71/phishguard`.
5. On **Configure Project**:
   - **Project Name:** `checklure` (this gives `checklure.vercel.app`)
   - **Framework Preset:** **Other**
   - **Root Directory:** click **Edit**, choose `docs`, **Continue**
   - **Build and Output Settings:** leave everything off/empty (plain HTML, no build step)
6. Click **Deploy**. After about a minute you get the address.

If Vercel gives a different address (for example because the name was taken in the meantime), tell
me the address: it has to be changed in `docs/index.html` (share tags), `app/main.py` (CORS) and
the docs.

### B2. Auto-deploy
Nothing more to do. Every push to `main` on GitHub deploys the site again. Pushes to other
branches get a preview address (`checklure-....vercel.app`), which the API also accepts.

## How the pieces find each other
- `docs/script.js`: on localhost the page calls `http://localhost:8000`; everywhere else it calls
  `https://lurelens-api.onrender.com`.
- `app/main.py` (CORS) accepts calls from `https://checklure.vercel.app`, its preview builds,
  localhost on any port and GitHub Codespaces. More sites can be added without code changes:
  on Render open **lurelens-api → Environment → Add Environment Variable**, key `ALLOWED_ORIGINS`
  (comma-separated addresses), then **Save, rebuild, and deploy**.
