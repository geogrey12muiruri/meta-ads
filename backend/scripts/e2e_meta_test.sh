#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export DJANGO_SETTINGS_MODULE=config.settings
.venv/bin/python <<'PY'
import json
import os
import sys
from pathlib import Path

import django
import httpx
from dotenv import load_dotenv

load_dotenv(Path(".env"), override=True)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.conf import settings

base = (settings.PUBLIC_BASE_URL or "http://127.0.0.1:8000").rstrip("/")
headers = {
    "ngrok-skip-browser-warning": "1",
    "Content-Type": "application/json",
    "Accept": "application/json",
}

def dump(label, resp):
    print(f"== {label} ==")
    print(f"HTTP {resp.status_code}")
    try:
        print(json.dumps(resp.json(), indent=2)[:4000])
    except Exception:
        print(resp.text[:1000])
    print()

client = httpx.Client(headers=headers, timeout=60.0, follow_redirects=True)

dump("health", client.get(f"{base}/api/health/"))

ws = client.get(f"{base}/api/auth/workspaces/").json()
if not ws:
    ws_resp = client.post(
        f"{base}/api/auth/workspaces/",
        json={"name": "Default Workspace", "business_name": "Default"},
    )
    ws_id = ws_resp.json()["id"]
else:
    ws_id = ws[0]["id"]
print(f"workspace_id={ws_id}\n")

token = (settings.META_ACCESS_TOKEN or "").strip()
if not token:
    dump(
        "oauth/start (META_ACCESS_TOKEN empty — open authorize_url)",
        client.get(f"{base}/api/auth/workspaces/{ws_id}/meta/oauth/start/"),
    )
    print("After approving in the browser, callback fills .env META_ACCESS_TOKEN.")
    print("Re-run: ./scripts/e2e_meta_test.sh")
    sys.exit(2)

dump(
    "sync-from-env (auto-discover IDs)",
    client.post(f"{base}/api/auth/workspaces/{ws_id}/meta/sync-from-env/"),
)
dump("connection", client.get(f"{base}/api/auth/workspaces/{ws_id}/meta/"))
dump("campaigns", client.get(f"{base}/api/campaigns/workspaces/{ws_id}/"))
dump(
    "dashboard",
    client.get(f"{base}/api/insights/workspaces/{ws_id}/dashboard/", params={"range": 7}),
)
PY
