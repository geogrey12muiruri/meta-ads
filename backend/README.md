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

## Phases

| Phase | App | What it delivers |
|-------|-----|------------------|
| 1 | `core` | Health check, project settings |
| 2 | `accounts` | Workspace + MetaConnection, OAuth / token / `.env` sync |
| 3 | `mcp_client` | HTTP JSON-RPC client for Ads MCP tools |
| 4 | `campaigns` | List / detail / pause / activate via MCP |
| 5 | `insights` | Dashboard + performance metrics |

## Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# fill META_* values (never commit .env)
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
| GET | `/api/campaigns/workspaces/<id>/` | List campaigns (MCP) |
| GET | `/api/campaigns/workspaces/<id>/<campaign_id>/` | Campaign detail |
| POST | `/api/campaigns/workspaces/<id>/<campaign_id>/pause/` | Pause campaign |
| POST | `/api/campaigns/workspaces/<id>/<campaign_id>/activate/` | Activate campaign |
| GET | `/api/insights/workspaces/<id>/dashboard/?range=7` | Dashboard metrics |
| GET | `/api/insights/workspaces/<id>/performance/?range=7` | Performance series |

## MCP tools used

- `ads_get_ad_accounts`
- `ads_get_ad_entities`
- `ads_update_entity`
- `ads_create_campaign`
- `ads_create_ad_set`
