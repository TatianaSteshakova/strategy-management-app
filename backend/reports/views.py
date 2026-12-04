from datetime import date

from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from common.numbers import decimals_to_str
from accounts.permissions import RolePermission, get_role
from projects.models import Project

from . import services


def read_period(request):
    """Период из ?from=ГГГГ-ММ-ДД&to=ГГГГ-ММ-ДД. По умолчанию — текущий месяц."""
    today = timezone.localdate()
    try:
        start = date.fromisoformat(request.query_params.get("from", today.replace(day=1).isoformat()))
        end = date.fromisoformat(request.query_params.get("to", today.isoformat()))
    except ValueError:
        raise ValidationError("Даты нужно передавать в формате ГГГГ-ММ-ДД.")
    if end < start:
        raise ValidationError("Конец периода раньше начала.")
    return start, end


class DashboardView(APIView):
    """Сводная панель. Состав блоков зависит от роли."""

    permission_classes = [IsAuthenticated, RolePermission]
    read_roles = (Role.DIRECTOR, Role.MANAGER, Role.ANALYST)
    write_roles = ()

    def get(self, request):
        start, end = read_period(request)
        role = get_role(request.user)
        data = {"period": [start, end], "goals": services.goals_overview()}
        if role in (Role.DIRECTOR, Role.ANALYST):
            data["utilization"] = services.utilization_report(start, end, with_people=False)
        if role == Role.DIRECTOR:
            data["margins"] = services.project_margins(start, end, Project.objects.all())
        return Response(decimals_to_str(data))


class UtilizationView(APIView):
    """Загрузка. По людям — только руководителю."""

    permission_classes = [IsAuthenticated, RolePermission]
    read_roles = (Role.DIRECTOR, Role.ANALYST)
    write_roles = ()

    def get(self, request):
        start, end = read_period(request)
        with_people = get_role(request.user) == Role.DIRECTOR
        return Response(decimals_to_str(services.utilization_report(start, end, with_people=with_people)))


class ProjectMarginsView(APIView):
    permission_classes = [IsAuthenticated, RolePermission]
    read_roles = (Role.DIRECTOR, Role.MANAGER)
    write_roles = ()

    def get(self, request):
        start, end = read_period(request)
        projects = Project.objects.all()
        if get_role(request.user) == Role.MANAGER:
            projects = projects.filter(manager=request.user)
        return Response(decimals_to_str(services.project_margins(start, end, projects)))
