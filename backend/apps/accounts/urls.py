from django.urls import path

from .views import (
    MetaConnectTokenView,
    MetaConnectionDetailView,
    MetaOAuthCallbackView,
    MetaOAuthStartView,
    MetaSyncFromEnvView,
    WorkspaceListCreateView,
)

urlpatterns = [
    path("workspaces/", WorkspaceListCreateView.as_view(), name="workspace-list"),
    path(
        "workspaces/<int:workspace_id>/meta/",
        MetaConnectionDetailView.as_view(),
        name="meta-connection",
    ),
    path(
        "workspaces/<int:workspace_id>/meta/oauth/start/",
        MetaOAuthStartView.as_view(),
        name="meta-oauth-start",
    ),
    path(
        "meta/callback/",
        MetaOAuthCallbackView.as_view(),
        name="meta-oauth-callback",
    ),
    path(
        "workspaces/<int:workspace_id>/meta/connect-token/",
        MetaConnectTokenView.as_view(),
        name="meta-connect-token",
    ),
    path(
        "workspaces/<int:workspace_id>/meta/sync-from-env/",
        MetaSyncFromEnvView.as_view(),
        name="meta-sync-from-env",
    ),
]
