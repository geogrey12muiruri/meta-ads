from django.conf import settings
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthView(APIView):
    """Phase 1: liveness check for the API."""

    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response(
            {
                "status": "ok",
                "service": "ad-assistant-api",
                "meta_ads_mcp_url": settings.META_ADS_MCP_URL,
                "scopes": settings.META_OAUTH_SCOPES,
            }
        )
