#!/usr/bin/env bash
# deploy_api.sh: upload the LureLens API (app/) to its Hugging Face Space.
# The Space then builds app/Dockerfile and restarts (takes a few minutes).
#
# One-time setup (from the repo root, with the project .venv active):
#     pip install huggingface_hub
#     hf auth login          # paste a token with "write" access
# Then, every time the API changes:
#     ./deploy_api.sh
#
# Only the files the Space needs are uploaded: the Dockerfile, the Space
# card (app/README.md), the API code and the trained model. The dataset,
# venv, tests and training scripts stay on your computer.
set -euo pipefail

SPACE="rehanix71/lurelens-api"
cd "$(dirname "$0")/app"

hf upload "$SPACE" . . --repo-type space \
  --include "Dockerfile" --include ".dockerignore" --include "README.md" \
  --include "requirements.txt" \
  --include "main.py" --include "features.py" --include "rules.py" \
  --include "model/*" \
  --commit-message "Deploy LureLens API from GitHub $(git rev-parse --short HEAD)"

echo "Uploaded. Build log: https://huggingface.co/spaces/$SPACE?logs=build"
echo "Live API (after the build): https://rehanix71-lurelens-api.hf.space/health"
