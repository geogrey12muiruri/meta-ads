# Ad Assistant — Django backend

Phase-based API that connects the Next.js frontend to **Meta Ads MCP** (`ads_mcp_management`) and an **OpenAI** agent for create/manage/audience flows.

## Architecture

```
Frontend (Next.js)
    → Django REST API
        → OpenAI assistant (optional chat / audience suggest)
        → MetaAdsMCPClient (JSON-RPC) + Graph interest search
            → https://mcp.facebook.com/ads
```

MCP auth: user access token as `Authorization: Bearer <token>`, scopes including **`ads_mcp_management`**.

## Phases

| Phase | App | What it delivers |
|-------|-----|------------------|
| 1 | `core` | Health check, project settings |
| 2 | `accounts` | Workspace + MetaConnection, OAuth / token / `.env` sync |
| 3 | `mcp_client` | HTTP JSON-RPC client for Ads MCP tools |
| 4 | `campaigns` | List / detail / pause / activate via MCP |
| 5 | `insights` | Dashboard + performance metrics |
| 6 | `assistant` | OpenAI tools → MCP create/manage + interest-ID audiences |

## Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# fill META_APP_ID, META_APP_SECRET, META_ACCESS_TOKEN, OPENAI_API_KEY
python manage.py migrate
python manage.py runserver 8000
```

Never commit `.env`. Use `.env.example` as the template (empty secrets).

## Tests

```bash
cd backend && source .venv/bin/activate && pytest
```

## Meta checklist (`ads_mcp_management`)

1. Meta app → use case **Create & manage ads with ads MCP server**
2. Advanced Access for `ads_mcp_management` (production / agency)
3. Also: `ads_read`, `ads_management`, `business_management`, `pages_show_list`, `instagram_basic`, `catalog_management`
4. User token with those scopes → sync via OAuth or `POST .../meta/connect-token/` / `sync-from-env`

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
| POST | `/api/assistant/workspaces/<id>/chat/` | OpenAI agent ↔ MCP tools |
| POST | `/api/assistant/workspaces/<id>/audience/suggest/` | Demographics + real interest IDs |
| GET | `/api/assistant/workspaces/<id>/interests/?q=` | Graph `adinterest` search |

### Assistant chat body

```json
{ "message": "Suggest an audience for Kenya tourism and create a paused OUTCOME_TRAFFIC campaign", "history": [] }
```

### Audience suggest body

```json
{ "brief": "Safari lodge bookings, Kenya adults 25-55 interested in travel" }
```

Returns demographics plus `targeting.flexible_spec` interests as `{"id","name"}` from Graph search (never invented IDs).

## MCP tools used

- `ads_get_ad_accounts`
- `ads_get_ad_entities`
- `ads_update_entity`
- `ads_create_campaign`
- `ads_create_ad_set`

Interest IDs come from Graph `/{version}/search?type=adinterest`, not from the LLM.
