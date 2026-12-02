# Deploying LureLens (free tiers only)

| Part | Host | Address |
|---|---|---|
| API (`app/`) | Hugging Face Spaces, Docker SDK, free CPU | https://rehanix71-lurelens-api.hf.space |
| Website (`docs/`) | Vercel, Hobby (free) plan | https://checklure.vercel.app |

```
Browser ──► Vercel (docs/) ──fetch /predict──► Hugging Face Space (app/Dockerfile, port 7860)
```

Deploy the API first, then the website.

## Part A: API on Hugging Face Spaces

### A1. Create the Space (browser, once)
1. Sign in at https://huggingface.co (account `rehanix71`).
2. Open https://huggingface.co/new-space and fill in:
   - **Owner:** rehanix71. **Space name:** `lurelens-api`
   - **Short description:** Phishing URL checker API
   - **License:** leave empty
   - **Select the Space SDK:** **Docker**, template **Blank**
   - **Space hardware:** **CPU basic (free)**
   - **Public**
3. Click **Create Space**. Ignore the instructions page it shows; the upload below replaces it.

### A2. Make an access token (browser, once)
1. Open https://huggingface.co/settings/tokens and click **Create new token**.
2. Token type **Write**, name `lurelens-deploy`, click **Create token**, and copy it.
   Keep it secret: never put it in the repo.

### A3. Upload the API (terminal)
```bash
cd /media/r7/R/project/Phishing
source .venv/bin/activate
pip install huggingface_hub     # once
hf auth login                   # once: paste the token from A2
./deploy_api.sh                 # every time the API changes
```
`deploy_api.sh` uploads only what the Space needs: `Dockerfile`, `README.md` (the Space settings
card), `requirements.txt`, `main.py`, `features.py`, `rules.py` and `model/`. Hugging Face then
builds the Docker image (about 3 to 5 minutes). Watch it on the Space page under **Logs**.

### A4. Check it
- https://rehanix71-lurelens-api.hf.space/health shows `{"status":"ok"}`
- https://rehanix71-lurelens-api.hf.space/docs opens the test page

Free Spaces go to sleep when nobody uses them for a while. The first check after that can take up
to a minute; the website says so while it waits.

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
  `https://rehanix71-lurelens-api.hf.space`.
- `app/main.py` (CORS) accepts calls from `https://checklure.vercel.app`, its preview builds,
  localhost on any port and GitHub Codespaces. More sites can be added without code changes:
  Space **Settings → Variables and secrets → New variable** `ALLOWED_ORIGINS`
  (comma-separated addresses).
