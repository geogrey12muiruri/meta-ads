from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import models

User = get_user_model()


class Workspace(models.Model):
    """Tenant workspace that owns a Meta connection."""

    name = models.CharField(max_length=255)
    business_name = models.CharField(max_length=255, blank=True)
    timezone = models.CharField(max_length=64, default="UTC")
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="workspaces",
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class MetaConnection(models.Model):
    """Stores Meta OAuth tokens and linked business assets for Ads MCP."""

    workspace = models.OneToOneField(
        Workspace,
        on_delete=models.CASCADE,
        related_name="meta_connection",
    )
    connected = models.BooleanField(default=False)
    access_token = models.TextField(blank=True)
    token_expires_at = models.DateTimeField(null=True, blank=True)
    ad_account_id = models.CharField(max_length=64, blank=True)
    ad_account_name = models.CharField(max_length=255, blank=True)
    ad_account_currency = models.CharField(max_length=8, blank=True)
    facebook_page_id = models.CharField(max_length=64, blank=True)
    facebook_page_name = models.CharField(max_length=255, blank=True)
    instagram_account_id = models.CharField(max_length=64, blank=True)
    pixel_id = models.CharField(max_length=64, blank=True)
    scopes = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Meta connection"

    def __str__(self) -> str:
        status = "connected" if self.connected else "disconnected"
        return f"{self.workspace.name} ({status})"

    @property
    def has_ads_mcp_management(self) -> bool:
        return "ads_mcp_management" in (self.scopes or [])

    @property
    def has_ads_management(self) -> bool:
        return "ads_management" in (self.scopes or [])

    @property
    def can_write_ads(self) -> bool:
        return self.has_ads_management or self.has_ads_mcp_management

    def mark_connected(self, *, access_token: str, scopes: list[str] | None = None) -> None:
        self.access_token = access_token
        self.scopes = scopes or list(settings.META_OAUTH_SCOPES)
        self.connected = True
        self.save(
            update_fields=[
                "access_token",
                "scopes",
                "connected",
                "updated_at",
            ]
        )
