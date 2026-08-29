from rest_framework import serializers

from .models import MetaConnection, Workspace
from .oauth import normalize_ad_account_id


class WorkspaceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Workspace
        fields = ["id", "name", "business_name", "timezone", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]


class MetaConnectionSerializer(serializers.ModelSerializer):
    ad_account = serializers.SerializerMethodField()
    facebook_page = serializers.CharField(source="facebook_page_name", read_only=True)
    has_ads_mcp_management = serializers.BooleanField(read_only=True)
    has_ads_management = serializers.BooleanField(read_only=True)

    class Meta:
        model = MetaConnection
        fields = [
            "connected",
            "ad_account",
            "ad_account_id",
            "ad_account_name",
            "ad_account_currency",
            "facebook_page",
            "facebook_page_id",
            "instagram_account_id",
            "pixel_id",
            "scopes",
            "has_ads_mcp_management",
            "has_ads_management",
            "updated_at",
        ]
        read_only_fields = fields

    def get_ad_account(self, obj: MetaConnection) -> str:
        return normalize_ad_account_id(obj.ad_account_id)


class ConnectTokenSerializer(serializers.Serializer):
    """Phase 2: paste a pre-obtained user access token (Ads MCP auth method)."""

    access_token = serializers.CharField(min_length=10)
    ad_account_id = serializers.CharField(required=False, allow_blank=True, default="")
    facebook_page_id = serializers.CharField(required=False, allow_blank=True, default="")
    facebook_page_name = serializers.CharField(required=False, allow_blank=True, default="")
    instagram_account_id = serializers.CharField(required=False, allow_blank=True, default="")
    pixel_id = serializers.CharField(required=False, allow_blank=True, default="")
    scopes = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        allow_empty=True,
    )
