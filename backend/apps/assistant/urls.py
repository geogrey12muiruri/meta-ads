from django.urls import path

from .views import (
    AssistantChatView,
    AssistantReadinessView,
    AudienceSuggestView,
    CampaignCreateLocalView,
    InterestSearchView,
)

urlpatterns = [
    path(
        "workspaces/<int:workspace_id>/readiness/",
        AssistantReadinessView.as_view(),
        name="assistant-readiness",
    ),
    path(
        "workspaces/<int:workspace_id>/chat/",
        AssistantChatView.as_view(),
        name="assistant-chat",
    ),
    path(
        "workspaces/<int:workspace_id>/audience/suggest/",
        AudienceSuggestView.as_view(),
        name="assistant-audience-suggest",
    ),
    path(
        "workspaces/<int:workspace_id>/interests/",
        InterestSearchView.as_view(),
        name="assistant-interest-search",
    ),
    path(
        "workspaces/<int:workspace_id>/campaigns/create-local/",
        CampaignCreateLocalView.as_view(),
        name="assistant-campaign-create-local",
    ),
]
