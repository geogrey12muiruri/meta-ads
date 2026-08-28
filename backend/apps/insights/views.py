from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import MetaConnection, Workspace
from apps.campaigns.services import CampaignServiceError

from .services import get_dashboard_metrics, get_performance_series


def _connection(workspace_id: int) -> MetaConnection:
    workspace = get_object_or_404(Workspace, pk=workspace_id)
    connection, _ = MetaConnection.objects.get_or_create(workspace=workspace)
    return connection


class DashboardMetricsView(APIView):
    def get(self, request, workspace_id: int):
        range_days = int(request.query_params.get("range", 7))
        try:
            data = get_dashboard_metrics(_connection(workspace_id), range_days=range_days)
        except CampaignServiceError as exc:
            return Response({"detail": str(exc)}, status=exc.status)
        return Response(data)


class PerformanceSeriesView(APIView):
    def get(self, request, workspace_id: int):
        range_days = int(request.query_params.get("range", 7))
        try:
            data = get_performance_series(_connection(workspace_id), range_days=range_days)
        except CampaignServiceError as exc:
            return Response({"detail": str(exc)}, status=exc.status)
        return Response({"results": data, "range": range_days})
