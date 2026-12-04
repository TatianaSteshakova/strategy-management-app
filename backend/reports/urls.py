from django.urls import path

from .views import DashboardView, ProjectMarginsView, UtilizationView

urlpatterns = [
    path("reports/dashboard/", DashboardView.as_view()),
    path("reports/utilization/", UtilizationView.as_view()),
    path("reports/project-margins/", ProjectMarginsView.as_view()),
]
