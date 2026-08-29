from urllib.parse import quote

from django.conf import settings
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .discovery import MetaDiscoveryError
from .models import MetaConnection, Workspace
from .oauth import (
    build_oauth_authorize_url,
    normalize_ad_account_id,
    scopes_can_write_ads,
    scopes_include_ads_mcp,
)
from .serializers import (
    ConnectTokenSerializer,
    MetaConnectionSerializer,
    WorkspaceSerializer,
)
from .sync import apply_discovery, connect_from_env_token, connect_from_oauth_code


class WorkspaceListCreateView(APIView):
    def get(self, request):
        qs = Workspace.objects.all()
        return Response(WorkspaceSerializer(qs, many=True).data)

    def post(self, request):
        serializer = WorkspaceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        workspace = serializer.save()
        MetaConnection.objects.get_or_create(workspace=workspace)
        return Response(WorkspaceSerializer(workspace).data, status=status.HTTP_201_CREATED)


class MetaConnectionDetailView(APIView):
    def get(self, request, workspace_id: int):
        workspace = get_object_or_404(Workspace, pk=workspace_id)
        connection, _ = MetaConnection.objects.get_or_create(workspace=workspace)
        return Response(MetaConnectionSerializer(connection).data)


class MetaOAuthStartView(APIView):
    """Return the Facebook Login URL that requests Marketing API scopes."""

    def get(self, request, workspace_id: int):
        get_object_or_404(Workspace, pk=workspace_id)
        state = f"workspace:{workspace_id}"
        url = build_oauth_authorize_url(state=state)
        return Response(
            {
                "authorize_url": url,
                "scopes": settings.META_OAUTH_SCOPES,
                "requires_ads_management": True,
                "redirect_uri": settings.META_REDIRECT_URI,
                "public_base_url": settings.PUBLIC_BASE_URL,
                "frontend_base_url": settings.FRONTEND_BASE_URL,
            }
        )


class MetaOAuthCallbackView(APIView):
    """
    OAuth redirect target (ngrok META_REDIRECT_URI).
    Exchanges code → long-lived token, discovers IDs, stores on workspace.
    """

    authentication_classes = []
    permission_classes = []

    def get(self, request):
        error = request.query_params.get("error") or request.query_params.get("error_code")
        error_message = (
            request.query_params.get("error_description")
            or request.query_params.get("error_message")
        )
        if error:
            return Response(
                {
                    "detail": "Meta OAuth rejected the request",
                    "error": error,
                    "reason": error_message,
                    "hint": (
                        "In Meta Developer → App settings: put ONLY the hostname in "
                        "App Domains (e.g. xxx.ngrok-free.app), put the FULL callback URL in "
                        "Facebook Login → Valid OAuth Redirect URIs, and set Website Site URL "
                        "to https://xxx.ngrok-free.app/. Do NOT put the callback URL in App Name."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        code = request.query_params.get("code")
        state = request.query_params.get("state", "")
        if not code:
            return Response(
                {
                    "detail": "Missing code",
                    "hint": "OAuth did not return an authorization code. Check App Domains + Valid OAuth Redirect URIs.",
                    "query": dict(request.query_params),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        workspace_id = None
        if state.startswith("workspace:"):
            try:
                workspace_id = int(state.split(":", 1)[1])
            except ValueError:
                workspace_id = None
        if not workspace_id:
            return Response({"detail": "Invalid state"}, status=status.HTTP_400_BAD_REQUEST)

        workspace = get_object_or_404(Workspace, pk=workspace_id)
        connection, _ = MetaConnection.objects.get_or_create(workspace=workspace)
        frontend = settings.FRONTEND_BASE_URL.rstrip("/")
        wants_json = "application/json" in (request.headers.get("Accept") or "")

        try:
            result = connect_from_oauth_code(connection, code, persist_env=True)
        except MetaDiscoveryError as exc:
            if wants_json:
                return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
            return HttpResponseRedirect(
                f"{frontend}/settings?oauth=error&detail={quote(str(exc))}"
            )

        if wants_json:
            return Response({"ok": True, **result})

        return HttpResponseRedirect(
            f"{frontend}/settings?oauth=success&workspace={workspace_id}"
        )


class MetaConnectTokenView(APIView):
    """Connect using a pre-obtained user access token; auto-discovers IDs when omitted."""

    def post(self, request, workspace_id: int):
        workspace = get_object_or_404(Workspace, pk=workspace_id)
        serializer = ConnectTokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        scopes = data.get("scopes") or []
        connection, _ = MetaConnection.objects.get_or_create(workspace=workspace)

        # If caller didn't pass asset IDs, discover them automatically
        auto = not any(
            [
                data.get("ad_account_id"),
                data.get("facebook_page_id"),
                data.get("instagram_account_id"),
                data.get("pixel_id"),
            ]
        )
        if auto:
            try:
                result = apply_discovery(connection, data["access_token"], persist_env=True)
            except MetaDiscoveryError as exc:
                return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
            if scopes and scopes_can_write_ads(scopes):
                connection.scopes = scopes
                connection.save(update_fields=["scopes", "updated_at"])
                result["scopes"] = scopes
                result["has_ads_management"] = connection.has_ads_management
                result["has_ads_mcp_management"] = connection.has_ads_mcp_management
            elif not connection.can_write_ads:
                merged = list(dict.fromkeys([*(connection.scopes or []), *settings.META_OAUTH_SCOPES]))
                connection.scopes = merged
                connection.save(update_fields=["scopes", "updated_at"])
                result["scopes"] = merged
                result["has_ads_management"] = connection.has_ads_management
                result["has_ads_mcp_management"] = connection.has_ads_mcp_management
            return Response(result)

        if scopes and not scopes_can_write_ads(scopes):
            return Response(
                {
                    "detail": "Token scopes must include ads_management for Marketing API access.",
                    "required_scope": "ads_management",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        connection.mark_connected(
            access_token=data["access_token"],
            scopes=scopes or list(settings.META_OAUTH_SCOPES),
        )
        connection.ad_account_id = normalize_ad_account_id(data.get("ad_account_id", ""))
        connection.facebook_page_id = data.get("facebook_page_id", "")
        connection.facebook_page_name = data.get("facebook_page_name", "")
        connection.instagram_account_id = data.get("instagram_account_id", "")
        connection.pixel_id = data.get("pixel_id", "")
        connection.save()
        return Response(MetaConnectionSerializer(connection).data)


class MetaSyncFromEnvView(APIView):
    """Load META_ACCESS_TOKEN from .env, discover IDs, attach to workspace."""

    def post(self, request, workspace_id: int):
        workspace = get_object_or_404(Workspace, pk=workspace_id)
        connection, _ = MetaConnection.objects.get_or_create(workspace=workspace)
        try:
            result = connect_from_env_token(connection)
        except MetaDiscoveryError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(result)
