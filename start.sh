#!/bin/bash
cd "$(dirname "$0")"
export VIRTUAL_ENV_DISABLE_PROMPT=1
source .venv/bin/activate
python3 -m http.server 5500 --directory docs > /dev/null 2>&1 &
WEB=$!
trap "kill $WEB" EXIT
echo "Website: http://localhost:5500   API: http://localhost:8000/docs"
uvicorn main:app --app-dir app --reload --port 8000
