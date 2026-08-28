from django.urls import path

from .views import (
    CampaignActivateView,
    CampaignDetailView,
    CampaignListView,
    CampaignPauseView,
)

urlpatterns = [
    path(
        "workspaces/<int:workspace_id>/",
        CampaignListView.as_view(),
        name="campaign-list",
    ),
    path(
        "workspaces/<int:workspace_id>/<str:campaign_id>/",
        CampaignDetailView.as_view(),
        name="campaign-detail",
    ),
    path(
        "workspaces/<int:workspace_id>/<str:campaign_id>/pause/",
        CampaignPauseView.as_view(),
        name="campaign-pause",
    ),
    path(
        "workspaces/<int:workspace_id>/<str:campaign_id>/activate/",
        CampaignActivateView.as_view(),
        name="campaign-activate",
    ),
]
