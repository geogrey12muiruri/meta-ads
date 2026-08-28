from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import MetaConnection, Workspace

from .services import (
    CampaignServiceError,
    activate_campaign,
    get_campaign,
    list_campaigns,
    pause_campaign,
)


def _connection(workspace_id: int) -> MetaConnection:
    workspace = get_object_or_404(Workspace, pk=workspace_id)
    connection, _ = MetaConnection.objects.get_or_create(workspace=workspace)
    return connection


class CampaignListView(APIView):
    def get(self, request, workspace_id: int):
        try:
            data = list_campaigns(_connection(workspace_id))
        except CampaignServiceError as exc:
            return Response({"detail": str(exc)}, status=exc.status)
        return Response({"results": data})


class CampaignDetailView(APIView):
    def get(self, request, workspace_id: int, campaign_id: str):
        try:
            data = get_campaign(_connection(workspace_id), campaign_id)
        except CampaignServiceError as exc:
            return Response({"detail": str(exc)}, status=exc.status)
        return Response(data)


class CampaignPauseView(APIView):
    def post(self, request, workspace_id: int, campaign_id: str):
        try:
            data = pause_campaign(_connection(workspace_id), campaign_id)
        except CampaignServiceError as exc:
            return Response({"detail": str(exc)}, status=exc.status)
        return Response(data)


class CampaignActivateView(APIView):
    def post(self, request, workspace_id: int, campaign_id: str):
        try:
            data = activate_campaign(_connection(workspace_id), campaign_id)
        except CampaignServiceError as exc:
            return Response({"detail": str(exc)}, status=exc.status)
        return Response(data)
