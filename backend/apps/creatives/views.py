from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import MetaConnection, Workspace

from .services import (
    CreativeServiceError,
    list_creatives,
    list_publish_targets,
    publish_creative,
)


def _connection(workspace_id: int) -> MetaConnection:
    workspace = get_object_or_404(Workspace, pk=workspace_id)
    connection, _ = MetaConnection.objects.get_or_create(workspace=workspace)
    return connection


class CreativeListView(APIView):
    def get(self, request, workspace_id: int):
        try:
            data = list_creatives(_connection(workspace_id))
        except CreativeServiceError as exc:
            return Response({"detail": str(exc)}, status=exc.status)
        return Response({"results": data})


class PublishTargetListView(APIView):
    def get(self, request, workspace_id: int):
        try:
            data = list_publish_targets(_connection(workspace_id))
        except CreativeServiceError as exc:
            return Response({"detail": str(exc)}, status=exc.status)
        return Response({"results": data})


class CreativePublishView(APIView):
    def post(self, request, workspace_id: int):
        body = request.data or {}
        try:
            data = publish_creative(
                _connection(workspace_id),
                creative_id=str(body.get("creative_id") or ""),
                ad_set_id=str(body.get("ad_set_id") or ""),
                ad_name=str(body.get("ad_name") or ""),
                activate=bool(body.get("activate")),
            )
        except CreativeServiceError as exc:
            return Response({"detail": str(exc)}, status=exc.status)
        return Response(data, status=201)
