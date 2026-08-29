from django.urls import path

from .views import (
    AssistantChatView,
    AssistantReadinessView,
    AudienceSuggestView,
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
]
