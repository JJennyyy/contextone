#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -d .venv ]]; then python3 -m venv .venv; fi
source .venv/bin/activate
python -m pip install -r requirements.txt
# .env is a trusted local shell configuration; never paste untrusted commands.
if [[ -f .env ]]; then set -a; source .env; set +a; fi
python -m app.cli init
exec python -m uvicorn app.main:app --host 127.0.0.1 --port 8765
