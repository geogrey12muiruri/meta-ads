from django.urls import path

from .views import DashboardMetricsView, PerformanceSeriesView

urlpatterns = [
    path(
        "workspaces/<int:workspace_id>/dashboard/",
        DashboardMetricsView.as_view(),
        name="insights-dashboard",
    ),
    path(
        "workspaces/<int:workspace_id>/performance/",
        PerformanceSeriesView.as_view(),
        name="insights-performance",
    ),
]
