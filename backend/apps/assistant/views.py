from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import MetaConnection, Workspace

from .agent import AssistantError, run_assistant
from .audience import suggest_audience
from .interests import InterestSearchError, search_ad_interests
from .readiness import assess_connection_readiness


def _connection(workspace_id: int) -> MetaConnection:
    workspace = get_object_or_404(Workspace, pk=workspace_id)
    connection, _ = MetaConnection.objects.get_or_create(workspace=workspace)
    return connection


class AssistantReadinessView(APIView):
    """Return whether the workspace can run assistant write tools."""

    def get(self, request, workspace_id: int):
        connection = _connection(workspace_id)
        return Response(assess_connection_readiness(connection))


class AssistantChatView(APIView):
    """OpenAI agent that manages Meta ads via Ads MCP + interest search."""

    def post(self, request, workspace_id: int):
        message = (request.data.get("message") or "").strip()
        if not message:
            return Response({"detail": "message is required"}, status=status.HTTP_400_BAD_REQUEST)
        history = request.data.get("history") or []
        connection = _connection(workspace_id)
        try:
            result = run_assistant(connection, message, history=history)
        except AssistantError as exc:
            return Response({"detail": str(exc)}, status=exc.status)
        return Response(result)


class AudienceSuggestView(APIView):
    """Suggest demographics + resolve Meta interest IDs for a brief."""

    def post(self, request, workspace_id: int):
        brief = (request.data.get("brief") or "").strip()
        if not brief:
            return Response({"detail": "brief is required"}, status=status.HTTP_400_BAD_REQUEST)
        connection = _connection(workspace_id)
        if not connection.access_token:
            return Response({"detail": "Meta account is not connected"}, status=400)
        try:
            result = suggest_audience(brief, access_token=connection.access_token)
        except Exception as exc:  # OpenAI / config errors
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        return Response(result)


class InterestSearchView(APIView):
    """Search Meta interest IDs by keyword."""

    def get(self, request, workspace_id: int):
        query = (request.query_params.get("q") or "").strip()
        if not query:
            return Response({"detail": "q is required"}, status=400)
        connection = _connection(workspace_id)
        if not connection.access_token:
            return Response({"detail": "Meta account is not connected"}, status=400)
        try:
            interests = search_ad_interests(query, access_token=connection.access_token)
        except InterestSearchError as exc:
            return Response({"detail": str(exc)}, status=502)
        return Response({"results": interests})
