# LureLens

A phishing URL checker. Paste a link and LureLens tells you whether it looks safe, suspicious or
likely phishing, how sure it is, and why.

**Author:** Muhammad Rehan

**Live:** https://checklure.vercel.app · **API:** https://rehanix71-lurelens-api.hf.space
([interactive docs](https://rehanix71-lurelens-api.hf.space/docs))

## How it works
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
the live site calls the Hugging Face API.

## Deploy
The API runs on Hugging Face Spaces (Docker, free CPU) and the site on Vercel (Hobby, free), which
redeploys on every push to `main`. Free Spaces sleep when idle, so the first check after a quiet
period can take up to a minute. Step-by-step: [DEPLOY.md](DEPLOY.md).

## Requirements files
| File | For |
|---|---|
| `app/requirements.txt` | Running the API |
| `app/requirements-dev.txt` | Running the tests (adds pytest and httpx2) |
| `app/requirements-train.txt` | Retraining the model (adds pandas and ucimlrepo) |

**Tests:**
```bash
pip install -r app/requirements-dev.txt
cd app && python -m pytest
```

**Retrain:** `pip install -r app/requirements-train.txt`, then `python app/train_url_model.py`.
The first run downloads the dataset with `ucimlrepo` (UCI id 967) into `app/data/` (not committed).

## Project structure
```
app/            FastAPI API, features, rules, training, tests, saved model and lists
                (app/README.md is the Hugging Face Space card)
docs/           Website (HTML, CSS, JavaScript)
deploy_api.sh   Uploads the API to Hugging Face Spaces
DEPLOY.md       How to deploy (Hugging Face Spaces + Vercel, free tiers)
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
