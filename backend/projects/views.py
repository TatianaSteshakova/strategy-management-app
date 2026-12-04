from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated

from accounts.audit import AuditMixin
from accounts.models import Role
from accounts.permissions import RolePermission, get_role

from .models import Employee, FinanceEntry, Project, TimeEntry
from .serializers import (
    EmployeeSerializer,
    FinanceEntrySerializer,
    ProjectSerializer,
    TimeEntrySerializer,
)


def only_own_projects(queryset, user, project_lookup):
    """Менеджер видит только записи по своим проектам.

    project_lookup: "manager" для самих проектов и "project__manager"
    для связанных записей (финансы, время).
    """
    if get_role(user) == Role.MANAGER:
        return queryset.filter(**{project_lookup: user})
    return queryset


def filter_by_project_param(queryset, request):
    project_id = request.query_params.get("project")
    if project_id and project_id.isdigit():
        return queryset.filter(project_id=int(project_id))
    return queryset


class ProjectViewSet(AuditMixin, viewsets.ModelViewSet):
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated, RolePermission]
    read_roles = (Role.DIRECTOR, Role.MANAGER)
    write_roles = (Role.DIRECTOR,)

    def get_queryset(self):
        return only_own_projects(Project.objects.all(), self.request.user, "manager")


class FinanceEntryViewSet(AuditMixin, viewsets.ModelViewSet):
    """Финансы — коммерческая тайна: пишет только руководитель."""

    serializer_class = FinanceEntrySerializer
    permission_classes = [IsAuthenticated, RolePermission]
    read_roles = (Role.DIRECTOR, Role.MANAGER)
    write_roles = (Role.DIRECTOR,)

    def get_queryset(self):
        qs = FinanceEntry.objects.select_related("project")
        qs = only_own_projects(qs, self.request.user, "project__manager")
        return filter_by_project_param(qs, self.request)


class EmployeeViewSet(AuditMixin, viewsets.ModelViewSet):
    """Данные о людях персональные: видит и меняет только руководитель."""

    queryset = Employee.objects.all()
    serializer_class = EmployeeSerializer
    permission_classes = [IsAuthenticated, RolePermission]
    read_roles = (Role.DIRECTOR,)
    write_roles = (Role.DIRECTOR,)


class TimeEntryViewSet(AuditMixin, viewsets.ModelViewSet):
    serializer_class = TimeEntrySerializer
    permission_classes = [IsAuthenticated, RolePermission]
    read_roles = (Role.DIRECTOR, Role.MANAGER)
    write_roles = (Role.DIRECTOR, Role.MANAGER)

    def get_queryset(self):
        qs = TimeEntry.objects.select_related("employee", "project")
        qs = only_own_projects(qs, self.request.user, "project__manager")
        return filter_by_project_param(qs, self.request)

    def _check_project(self, serializer):
        """Менеджер не может вносить время в чужой проект."""
        if get_role(self.request.user) != Role.MANAGER:
            return
        project = serializer.validated_data.get("project")
        if project is None and serializer.instance is not None:
            project = serializer.instance.project
        if project is None or project.manager_id != self.request.user.id:
            raise PermissionDenied("Это не ваш проект.")

    def perform_create(self, serializer):
        self._check_project(serializer)
        super().perform_create(serializer)

    def perform_update(self, serializer):
        self._check_project(serializer)
        super().perform_update(serializer)
