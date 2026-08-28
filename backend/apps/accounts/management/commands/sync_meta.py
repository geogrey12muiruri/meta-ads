from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

from apps.accounts.models import MetaConnection, Workspace
from apps.accounts.oauth import build_oauth_authorize_url
from apps.accounts.sync import connect_from_env_token
from apps.accounts.discovery import MetaDiscoveryError
from apps.campaigns.services import CampaignServiceError, list_campaigns
from apps.insights.services import get_dashboard_metrics


class Command(BaseCommand):
    help = "Sync Meta connection from META_ACCESS_TOKEN (.env) and print discovered IDs"

    def add_arguments(self, parser):
        parser.add_argument("--workspace-id", type=int, default=None)
        parser.add_argument("--workspace-name", default="Default Workspace")

    def handle(self, *args, **options):
        if not settings.META_APP_ID or not settings.META_APP_SECRET:
            raise CommandError("META_APP_ID / META_APP_SECRET missing in .env")

        ws_id = options["workspace_id"]
        if ws_id:
            workspace = Workspace.objects.get(pk=ws_id)
        else:
            workspace, _ = Workspace.objects.get_or_create(
                name=options["workspace_name"],
                defaults={"business_name": options["workspace_name"], "timezone": "UTC"},
            )
        connection, _ = MetaConnection.objects.get_or_create(workspace=workspace)

        if not settings.META_ACCESS_TOKEN:
            url = build_oauth_authorize_url(state=f"workspace:{workspace.id}")
            self.stdout.write(self.style.WARNING("META_ACCESS_TOKEN is empty."))
            self.stdout.write(f"workspace_id={workspace.id}")
            self.stdout.write(f"Open this URL, approve, then callback will fill .env:\n{url}")
            self.stdout.write(f"redirect_uri={settings.META_REDIRECT_URI}")
            return

        try:
            result = connect_from_env_token(connection)
        except MetaDiscoveryError as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(self.style.SUCCESS("Connected + discovered IDs:"))
        for key in (
            "ad_account_id",
            "facebook_page_id",
            "facebook_page_name",
            "instagram_account_id",
            "pixel_id",
        ):
            self.stdout.write(f"  {key}={result.get(key)}")
        self.stdout.write(f"  discovery={result.get('discovery')}")

        try:
            campaigns = list_campaigns(connection)
            self.stdout.write(self.style.SUCCESS(f"campaigns={len(campaigns)}"))
            for c in campaigns[:5]:
                self.stdout.write(f"  - {c.get('id')} {c.get('name')} [{c.get('status')}]")
        except CampaignServiceError as exc:
            self.stdout.write(self.style.WARNING(f"campaigns error: {exc}"))

        try:
            metrics = get_dashboard_metrics(connection, range_days=7)
            self.stdout.write(self.style.SUCCESS(f"dashboard={metrics}"))
        except CampaignServiceError as exc:
            self.stdout.write(self.style.WARNING(f"insights error: {exc}"))
