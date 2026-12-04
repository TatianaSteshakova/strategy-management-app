from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import EmployeeViewSet, FinanceEntryViewSet, ProjectViewSet, TimeEntryViewSet

router = SimpleRouter()
router.register("projects", ProjectViewSet, basename="project")
router.register("finance", FinanceEntryViewSet, basename="finance")
router.register("employees", EmployeeViewSet, basename="employee")
router.register("time-entries", TimeEntryViewSet, basename="time-entry")

urlpatterns = [path("", include(router.urls))]
