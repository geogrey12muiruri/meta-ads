# Ad Assistant — Django backend

Phase-based API that connects the Next.js frontend to **Meta Ads MCP** using the `ads_mcp_management` permission.

## Architecture

```
Frontend (Next.js)
    → Django REST API
        → MetaAdsMCPClient (JSON-RPC)
            → https://mcp.facebook.com/ads
```

Authentication to Ads MCP uses a **user access token** in `Authorization: Bearer <token>`, with scopes including **`ads_mcp_management`**.

## Phases (this commit)

| Phase | App | What it delivers |
|-------|-----|------------------|
| 1 | `core` | Health check, project settings |
| 2 | `accounts` | Workspace + MetaConnection, OAuth / token / `.env` sync |
| 3 | `mcp_client` | HTTP JSON-RPC client for Ads MCP tools |

## Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# fill META_APP_ID / META_APP_SECRET / META_ACCESS_TOKEN (never commit .env)
python manage.py migrate
python manage.py runserver 8000
```

## Tests

```bash
cd backend && source .venv/bin/activate && pytest
```

## Key API routes

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health/` | Liveness + declared MCP scopes |
| GET/POST | `/api/auth/workspaces/` | List / create workspaces |
| GET | `/api/auth/workspaces/<id>/meta/` | Connection status |
| GET | `/api/auth/workspaces/<id>/meta/oauth/start/` | Facebook OAuth URL |
| POST | `/api/auth/workspaces/<id>/meta/connect-token/` | Attach access token |
| POST | `/api/auth/workspaces/<id>/meta/sync-from-env/` | Load token from `.env` |
