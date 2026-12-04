from django.db import transaction
from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import SAFE_METHODS, BasePermission, IsAuthenticated

from accounts.audit import AuditMixin
from accounts.models import Role
from accounts.permissions import RolePermission, get_role

from .models import Goal, Initiative, KeyResult, KeyResultSnapshot
from .serializers import GoalSerializer, InitiativeSerializer, KeyResultSerializer


class GoalViewSet(AuditMixin, viewsets.ModelViewSet):
    serializer_class = GoalSerializer
    permission_classes = [IsAuthenticated, RolePermission]
    read_roles = (Role.DIRECTOR, Role.MANAGER, Role.ANALYST)
    write_roles = (Role.DIRECTOR,)

    def get_queryset(self):
        return Goal.objects.prefetch_related("key_results")


class KeyResultViewSet(AuditMixin, viewsets.ModelViewSet):
    serializer_class = KeyResultSerializer
    permission_classes = [IsAuthenticated, RolePermission]
    read_roles = (Role.DIRECTOR, Role.MANAGER, Role.ANALYST)
    write_roles = (Role.DIRECTOR,)

    def get_queryset(self):
        qs = KeyResult.objects.select_related("goal")
        goal_id = self.request.query_params.get("goal")
        if goal_id and goal_id.isdigit():
            qs = qs.filter(goal_id=int(goal_id))
        return qs

    def perform_create(self, serializer):
        with transaction.atomic():
            super().perform_create(serializer)
            self._save_snapshot(serializer.instance)

    def perform_update(self, serializer):
        old_value = serializer.instance.current_value
        with transaction.atomic():
            super().perform_update(serializer)
            if serializer.instance.current_value != old_value:
                self._save_snapshot(serializer.instance)

    @staticmethod
    def _save_snapshot(key_result):
        KeyResultSnapshot.objects.create(key_result=key_result, value=key_result.current_value)


class InitiativeObjectPermission(BasePermission):
    """Менеджер может двигать только инициативы, где он ответственный."""

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        role = get_role(request.user)
        if role == Role.DIRECTOR:
            return True
        return (
            role == Role.MANAGER
            and request.method in ("PUT", "PATCH")
            and obj.responsible_id == request.user.id
        )


class InitiativeViewSet(AuditMixin, viewsets.ModelViewSet):
    serializer_class = InitiativeSerializer
    permission_classes = [IsAuthenticated, RolePermission, InitiativeObjectPermission]
    read_roles = (Role.DIRECTOR, Role.MANAGER, Role.ANALYST)
    write_roles = (Role.DIRECTOR, Role.MANAGER)

    def get_queryset(self):
        qs = Initiative.objects.select_related("goal")
        goal_id = self.request.query_params.get("goal")
        if goal_id and goal_id.isdigit():
            qs = qs.filter(goal_id=int(goal_id))
        return qs

    def perform_create(self, serializer):
        if get_role(self.request.user) != Role.DIRECTOR:
            raise PermissionDenied("Создавать инициативы может только руководитель.")
        super().perform_create(serializer)

    def perform_update(self, serializer):
        if get_role(self.request.user) == Role.MANAGER:
            # менеджеру разрешено менять только статус
            extra = set(serializer.validated_data) - {"status", "version"}
            if extra:
                raise PermissionDenied("Менеджер может менять только статус инициативы.")
        super().perform_update(serializer)
