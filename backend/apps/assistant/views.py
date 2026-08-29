from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import MetaConnection, Workspace

from .agent import AssistantError, run_assistant
from .audience import suggest_audience
from .errors import ToolExecutionError
from .interests import InterestSearchError, search_ad_interests
from .playbook import create_local_campaign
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


class CampaignCreateLocalView(APIView):
    """Run suggest_audience → create_campaign → create_ad_set in one request."""

    def post(self, request, workspace_id: int):
        brief = (request.data.get("brief") or "").strip()
        campaign_name = (request.data.get("campaign_name") or "").strip()
        if not brief:
            return Response({"detail": "brief is required"}, status=status.HTTP_400_BAD_REQUEST)
        if not campaign_name:
            return Response({"detail": "campaign_name is required"}, status=400)

        connection = _connection(workspace_id)
        readiness = assess_connection_readiness(connection)
        if not readiness["ready"]:
            return Response(
                {"detail": " ".join(readiness["blockers"]), "readiness": readiness},
                status=400,
            )

        arguments = {
            "brief": brief,
            "campaign_name": campaign_name,
            "objective": request.data.get("objective"),
            "total_budget_cents": request.data.get("total_budget_cents"),
            "daily_budget_cents": request.data.get("daily_budget_cents"),
            "run_days": request.data.get("run_days"),
            "ad_set_name": request.data.get("ad_set_name"),
            "billing_event": request.data.get("billing_event"),
            "optimization_goal": request.data.get("optimization_goal"),
        }
        try:
            result = create_local_campaign(connection, arguments)
        except ToolExecutionError as exc:
            return Response(exc.to_tool_payload(), status=exc.status)
        except Exception as exc:  # OpenAI / MCP errors
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        return Response(result)
