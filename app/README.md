# LureLens API

The API behind [LureLens](https://checklure.vercel.app), a phishing URL checker. It runs on
Render's free plan (see `render.yaml` in the repo root and `DEPLOY.md`).

## Endpoints
- `GET /`: short info and the model's test metrics
- `GET /health`: `{"status": "ok"}`
- `POST /predict` with `{"url": "https://example.com"}`: verdict, phishing probability, top
  reasons, feature contributions (with each feature's value and typical value) and rule warnings
- `GET /docs`: interactive test page

```bash
curl -X POST https://lurelens-api.onrender.com/predict \
  -H "Content-Type: application/json" -d '{"url": "https://github.com"}'
```

The free service sleeps after 15 minutes without traffic; the first request after that takes
about a minute. A second opinion, not a security product.
