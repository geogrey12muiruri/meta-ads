"""Django settings for Ad Assistant backend."""

from pathlib import Path
import os

import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Always load backend/.env (not cwd-dependent); override so edits take effect on reload
load_dotenv(BASE_DIR / ".env", override=True)

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "dev-insecure-change-me")
DEBUG = os.getenv("DJANGO_DEBUG", "true").lower() in {"1", "true", "yes"}

_render_host = os.getenv("RENDER_EXTERNAL_HOSTNAME", "").strip()
_default_hosts = "localhost,127.0.0.1,.onrender.com"
if _render_host:
    _default_hosts = f"{_default_hosts},{_render_host}"
ALLOWED_HOSTS = [
    h.strip()
    for h in os.getenv("DJANGO_ALLOWED_HOSTS", _default_hosts).split(",")
    if h.strip()
]

_csrf_defaults = ["http://localhost:3000", "http://127.0.0.1:3000"]
if _render_host:
    _csrf_defaults.extend([f"https://{_render_host}", f"http://{_render_host}"])
CSRF_TRUSTED_ORIGINS = [
    o.strip()
    for o in os.getenv("DJANGO_CSRF_TRUSTED_ORIGINS", ",".join(_csrf_defaults)).split(",")
    if o.strip()
]
PUBLIC_BASE_URL = os.getenv(
    "PUBLIC_BASE_URL",
    f"https://{_render_host}" if _render_host else "http://127.0.0.1:8000",
).rstrip("/")

_cors_default = "http://localhost:3000,http://127.0.0.1:3000"
if _render_host:
    _cors_default = f"{_cors_default},https://meta-ads-web-tv5v.onrender.com"
FRONTEND_BASE_URL = os.getenv(
    "FRONTEND_BASE_URL",
    next(
        (
            origin.strip()
            for origin in _cors_default.split(",")
            if origin.strip() and "localhost" not in origin and "127.0.0.1" not in origin
        ),
        "http://localhost:3000",
    ),
).rstrip("/")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "apps.core",
    "apps.accounts",
    "apps.mcp_client",
    "apps.meta_graph",
    "apps.campaigns",
    "apps.creatives",
    "apps.insights",
    "apps.assistant",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

CORS_ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if o.strip()
]

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
    ],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
}

# Meta / Ads MCP
META_APP_ID = os.getenv("META_APP_ID", "")
META_APP_SECRET = os.getenv("META_APP_SECRET", "")
META_REDIRECT_URI = os.getenv(
    "META_REDIRECT_URI",
    f"{PUBLIC_BASE_URL}/api/auth/meta/callback/",
)
META_API_VERSION = os.getenv("META_API_VERSION", "v22.0")
META_ADS_MCP_URL = os.getenv("META_ADS_MCP_URL", "https://mcp.facebook.com/ads")
META_ACCESS_TOKEN = os.getenv("META_ACCESS_TOKEN", "").strip().strip('"')
META_GRAPH_BASE = f"https://graph.facebook.com/{META_API_VERSION}"

# OpenAI (assistant → Ads MCP)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip().strip('"')
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# Required scopes for Ads MCP (ads_mcp_management is mandatory)
META_OAUTH_SCOPES = [
    "ads_mcp_management",
    "ads_read",
    "ads_management",
    "catalog_management",
    "business_management",
    "pages_show_list",
    "instagram_basic",
]
