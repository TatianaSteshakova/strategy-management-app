"""Заполнение базы вымышленными данными для показа и скриншотов.

Все имена, суммы и часы выдуманы. Реальных данных компании команда не
содержит. Пароль в коде не хранится: его передают параметром, иначе
команда генерирует случайный и печатает один раз.
"""
import secrets
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import Profile, Role
from projects.models import Employee, FinanceEntry, Project, TimeEntry
from strategy.models import Goal, Initiative, KeyResult, KeyResultSnapshot

User = get_user_model()

DEMO_USERS = [
    ("demo_director", Role.DIRECTOR, "Демо", "Руководитель"),
    ("demo_manager", Role.MANAGER, "Демо", "Менеджер"),
    ("demo_analyst", Role.ANALYST, "Демо", "Аналитик"),
    ("demo_admin", Role.ADMIN, "Демо", "Администратор"),
]


class Command(BaseCommand):
    help = "Создаёт демо-пользователей и вымышленные данные"

    def add_arguments(self, parser):
        parser.add_argument("--password", help="Пароль для демо-пользователей (от 12 символов)")

    @transaction.atomic
    def handle(self, *args, **options):
        if User.objects.filter(username__startswith="demo_").exists():
            raise CommandError("Демо-данные уже созданы. Удалите demo_* вручную или пересоздайте базу.")

        password = options.get("password") or secrets.token_urlsafe(14)
        users = {}
        for username, role, first, last in DEMO_USERS:
            user = User.objects.create_user(
                username=username, password=password, first_name=first, last_name=last
            )
            Profile.objects.update_or_create(user=user, defaults={"role": role})
            users[role] = user

        today = date.today()
        month_start = today.replace(day=1)

        goals = [
            ("Рост доходности", "finance", "Маржа по проектам, %", "20", "35", "27"),
            ("Удовлетворённость заказчиков", "clients", "Оценка заказчиков, баллы", "7", "9", "8.2"),
            ("Предсказуемость поставки", "processes", "Этапы в срок, %", "60", "90", "72"),
            ("Развитие экспертизы", "learning", "Пройдено обучений, шт", "0", "12", "3"),
        ]
        for title, perspective, kr_title, start, target, current in goals:
            goal = Goal.objects.create(
                title=title,
                perspective=perspective,
                owner=users[Role.DIRECTOR],
                period_start=date(today.year, 1, 1),
                period_end=date(today.year, 12, 31),
            )
            kr = KeyResult.objects.create(
                goal=goal,
                title=kr_title,
                start_value=Decimal(start),
                target_value=Decimal(target),
                current_value=Decimal(current),
            )
            KeyResultSnapshot.objects.create(key_result=kr, value=kr.current_value)
            Initiative.objects.create(
                goal=goal,
                title=f"Инициатива по цели «{title}»",
                responsible=users[Role.MANAGER],
                deadline=today + timedelta(days=90),
            )

        project = Project.objects.create(
            name="Демо-проект А",
            client="Вымышленный заказчик",
            manager=users[Role.MANAGER],
            start_date=month_start,
        )
        FinanceEntry.objects.create(project=project, kind="revenue", amount=Decimal("500000"), date=month_start)
        FinanceEntry.objects.create(project=project, kind="cost", amount=Decimal("340000"), date=month_start)

        for name, position in [("Сотрудник 1", "Backend"), ("Сотрудник 2", "Frontend")]:
            employee = Employee.objects.create(full_name=name, position=position)
            TimeEntry.objects.create(
                employee=employee, project=project, date=month_start, hours=Decimal("6"), billable=True
            )

        self.stdout.write(self.style.SUCCESS("Демо-данные созданы."))
        self.stdout.write("Пользователи: " + ", ".join(u[0] for u in DEMO_USERS))
        if not options.get("password"):
            self.stdout.write(f"Пароль (показан один раз): {password}")
