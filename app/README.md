---
title: LureLens API
colorFrom: gray
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
short_description: Phishing URL checker API (FastAPI + scikit-learn)
---

# LureLens API

The API behind [LureLens](https://checklure.vercel.app), a phishing URL checker.
Source code, model details and limits: https://github.com/rehanix71/phishguard

The block at the top of this file is the Hugging Face Spaces settings (Docker SDK, port 7860).

## Endpoints
- `GET /`: short info and the model's test metrics
- `GET /health`: `{"status": "ok"}`
- `POST /predict` with `{"url": "https://example.com"}`: verdict, phishing probability, top
  reasons, feature contributions and rule warnings
- `GET /docs`: interactive test page

```bash
curl -X POST https://rehanix71-lurelens-api.hf.space/predict \
  -H "Content-Type: application/json" -d '{"url": "https://github.com"}'
```

A second opinion, not a security product. Test-set numbers are not real-world accuracy.
