from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import GoalViewSet, InitiativeViewSet, KeyResultViewSet

router = SimpleRouter()
router.register("goals", GoalViewSet, basename="goal")
router.register("key-results", KeyResultViewSet, basename="key-result")
router.register("initiatives", InitiativeViewSet, basename="initiative")

urlpatterns = [path("", include(router.urls))]
