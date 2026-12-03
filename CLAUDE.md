# CLAUDE.md

## Product
- Name: **LureLens** (renamed from PhishGuard). A phishing URL checker: the user pastes a URL
  and gets a verdict, a calibrated probability, the top model reasons and separate
  rule-based warnings.
- Backend: `app/` (FastAPI). Website: `docs/` (static).
- Live site: https://checklure.vercel.app (Vercel project `checklure`, root directory `docs`,
  auto-deploys on every push to `main`).
- Live API: https://lurelens-api.onrender.com (Render free web service `lurelens-api`, Python,
  no Docker, settings in `render.yaml`, auto-deploys when `app/` changes on `main`). Steps in
  `DEPLOY.md`. Hugging Face Docker Spaces are paid for this account: do not use them.
- If either address changes, update `docs/script.js` (PUBLIC_API_URL), `docs/index.html` (share
  tags), `app/main.py` (CORS), README, DEPLOY.md and this file.
- Tests: `app/tests` (pytest). GitHub Actions (`.github/workflows/tests.yml`) runs them on every
  push and pull request; the badge is at the top of README.

## Browser extension (`extension/`)
- One Manifest V3 extension for **Chrome (121+) and Firefox (140+)**: `background` lists both
  `service_worker` (Chrome) and `scripts` (Firefox); `browser_specific_settings.gecko` holds the
  Firefox id `lurelens@rehanix71`, `strict_min_version` and `data_collection_permissions`
  (`browsingActivity`).
- Popup: current tab URL + Check; verdict, probability, who decided, top 3 reasons, warnings.
  Right-click "Check this link with LureLens" saves the link in `chrome.storage.session` and opens
  the popup. Only send a URL to the API when the user clicks Check or the menu item.
- Permissions are only `activeTab` (read the current tab URL after the icon is clicked),
  `contextMenus` (the right-click item) and `storage` (hand the link to the popup, remember the
  theme). No host permissions; do not add more without a clear reason.
- The API CORS (`app/main.py`) allows `chrome-extension://<32 letters a-p>` and
  `moz-extension://<uuid>`; keep the tests for both.
- Same design rules as the site. Fonts (woff2 + OFL licences) and Lucide icons (`icons.js`) are
  bundled because extensions may not load code from the web. No innerHTML for API text.
- Load: Chrome `chrome://extensions` → Developer mode → Load unpacked → `extension/`. Firefox
  `about:debugging#/runtime/this-firefox` → Load Temporary Add-on → `extension/manifest.json`.

## Working rules
- After every step, update PROGRESS.md to match the repo and remove anything that no longer exists.
- PROGRESS.md is always written in simple Roman Urdu. Everything else in the repo (code, comments,
  website text, README) stays in English.
- Push to GitHub after every step. Use only free tools and free tiers (Vercel, Render,
  GitHub Pages, Codespaces). Never suggest paid services.
- Work on localhost first, then deploy (Vercel for the site, Render for the API).
- Local preview: API with `uvicorn main:app --app-dir app --reload --port 8000`, site with
  VS Code Live Server.
- Talk to me in simple English.
- Never commit or push. Never add Co-Authored-By or any Claude credit to commits. Only give me the
  git commands to run myself.

## Feature plan (build in this order)
1. **Live URL checker**: verdict band (safe / suspicious / likely phishing), confidence and the
   top 3 reasons, with the API deployed on a free host.
2. **Explain panel**: a simple chart of feature contributions for the checked URL.
3. **Browser extension** that warns on links. Start only after the website works.

Maybe later: history, share.

## Design rules for the website (`docs/`)
Apply these to all work on the site.

### Style: minimalism
- Lots of white space, monochrome (black, white, greys), clean typography. No accent colour
  (except the reading-guide accent in the How it works flow).
- Few borders and no heavy shadows or gradients. Let spacing and type create the structure.

### Colours: Monochrome
Black, white and greys only. **No accent colour.** Colour is used only for verdicts, with one
exception: the reading-guide accent in the How it works flow (below).
Dark mode is the default; keep the light/dark toggle. Every colour is a CSS variable on `:root`
(dark) and `:root[data-theme="light"]`. All text must be at least 4.5 : 1.

| Token | Dark | Light | Use |
|---|---|---|---|
| bg | `#000000` | `#FFFFFF` | page background |
| surface | `#111111` | `#F4F4F5` | cards, inputs |
| border | `#27272A` | `#E4E4E7` | lines (decorative) |
| text | `#FAFAFA` | `#09090B` | body text, headings, links, icons, focus ring |
| muted | `#A1A1AA` | `#52525B` | secondary text, captions |
| btn-bg / btn-text | `#FAFAFA` / `#000000` | `#09090B` / `#FFFFFF` | buttons: white on the black page, black on the white page |

**Verdict colours** (the only colour on the site):

| Verdict | Fill (bars, both modes) | Text and icons, dark | Text and icons, light |
|---|---|---|---|
| safe | `#22C55E` | `#22C55E` | `#166534` |
| suspicious | `#F59E0B` | `#F59E0B` | `#92400E` |
| phishing | `#EF4444` | `#EF4444` | `#B91C1C` |

In light mode the fill colours are too faint as text (green 2.3, amber 2.2, red 3.8 : 1 on white),
so verdict text and icons use the darker shades. Lowest text contrast: dark phishing on cards 5.0,
light phishing on cards 5.9, buttons 19.9.

A verdict never relies on colour alone: always show an icon and a text label next to it.

**Reading-guide accent** (the one exception, only in the How it works reading mode, `flow.css`):
tokens `--guide` and `--guide-mark` in `style.css`. Used for the current word (accent text on a
soft highlighter marker), the active box's border and the moving dot. Nowhere else on the site,
and never for verdicts.

| Token | Dark | Light | Contrast |
|---|---|---|---|
| guide (current word, active border, dot) | `#FACC15` | `#854D0E` | word on marker: dark 8.2, light 5.4 : 1; border/dot on page: dark 12.3, light 6.2 : 1 |
| guide-mark (highlighter behind the current word) | `#FACC15` at 18% | `#FACC15` at 40% | decorative |

Words already read use `text`, words not read yet use `muted`.

### Typography
- **Plus Jakarta Sans** (geometric, weight 600) for headings, the logo and the verdict.
  Labels are sentence case, never uppercase with wide letter spacing.
- **Inter** for body text.
- **JetBrains Mono** only for URLs and numbers.
- All from Google Fonts. Use the type scale and spacing tokens in `style.css`, not system fonts.

### Icons
- **Lucide** only, outline, one size (20px) and one stroke (1.75) everywhere, set by `--icon` and
  `--icon-stroke` in `style.css`. Do not override icon sizes per element.
- No emoji icons anywhere on the site.

### Page structure (simple front page)
1. **Hero**: short headline and the URL checker (with a few example URLs)
2. **Result card**: verdict, probability and who decided, top reasons, and rule warnings
   (warnings only when there are any)

Layout by width (`style.css`): phones below 768px, one column. Tablets 768 to 1199px, wider
content (max 1120px), reasons and warnings side by side. Laptops and PCs from 1200px use the full
width (side padding up to 80px, capped at 1760px): checker left (sticky) and result card right; before the
first check the right side shows the three verdict bands. Paragraphs stay at most 60ch (about 70
characters) wide.
3. **How it works** (linked in the header): an animated, interactive flow (`docs/flow.js`,
   `docs/flow.css`, plain JS/CSS). 8 boxes joined by lines (browser/extension → script.js → API on
   Render → main.py → rules.py → features.py → model → result); a glowing dot with the hostname
   travels between them (label under the dot). Guided reading mode: Start moves the dot to a box;
   only that box is highlighted (thick border, bigger bold icon and title; others fade to 40%,
   done steps get a check mark; a big "Step 5 of 8: rules.py" label above). The box opens and its
   text appears under it, lighting up word by word (dim grey to white, a pause after full stops); when it
   is all lit, wait, then the same transition every time: box closes -> dot travels (same time for
   any distance) -> next box opens -> words start, one easing, no jumps (the box height animates,
   one smooth scroll keeps it in view). The text has 3
   parts in very simple English (what it does, like in real life, what it found for this URL)
   with the real API data. Controls: Start/Pause, Next step, Previous, Restart, speed Slow /
   Normal (default) / Fast, which sets ms per word, wait, travel and box time (table in FLOW.md); clicking a box jumps there and reads it. 3 examples
   (phishing, safe by list, suspicious) and a box for any URL; live API first, saved answers from
   `docs/flow-samples.js` if it is asleep. With prefers-reduced-motion: no moving dot and no word
   animation, all text shown at once. `docs/flow.html` is the offline single-file copy. After changing
   flow.js, flow.css, the model or the rules, run `app/.venv/bin/python tools/build_flow.py`
   (a test fails if the files are out of date). Details in `FLOW.md`.
4. **Footer**: author (Muhammad Rehan), GitHub link and the dataset credit

No stats strip, dataset numbers, Model & limits section, tech stack or long text on the page.
Metrics and the honest limits live in `README.md`. Never present test metrics as real-world accuracy.
