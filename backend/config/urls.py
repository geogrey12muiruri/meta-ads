from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("apps.core.urls")),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/campaigns/", include("apps.campaigns.urls")),
    path("api/creatives/", include("apps.creatives.urls")),
    path("api/insights/", include("apps.insights.urls")),
    path("api/assistant/", include("apps.assistant.urls")),
]
