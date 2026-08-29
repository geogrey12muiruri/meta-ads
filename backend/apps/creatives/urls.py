from django.urls import path

from .views import CreativeListView, CreativePublishView, PublishTargetListView

urlpatterns = [
    path(
        "workspaces/<int:workspace_id>/",
        CreativeListView.as_view(),
        name="creative-list",
    ),
    path(
        "workspaces/<int:workspace_id>/ad-sets/",
        PublishTargetListView.as_view(),
        name="creative-publish-targets",
    ),
    path(
        "workspaces/<int:workspace_id>/publish/",
        CreativePublishView.as_view(),
        name="creative-publish",
    ),
]
