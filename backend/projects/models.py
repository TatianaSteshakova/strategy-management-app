from django.conf import settings
from django.db import models


class ProjectStatus(models.TextChoices):
    ACTIVE = "active", "Активный"
    PAUSED = "paused", "Приостановлен"
    CLOSED = "closed", "Завершён"


class Project(models.Model):
    name = models.CharField(max_length=200)
    client = models.CharField(max_length=200, blank=True)
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="managed_projects",
    )
    status = models.CharField(
        max_length=20, choices=ProjectStatus.choices, default=ProjectStatus.ACTIVE
    )
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["name"]
        verbose_name = "Проект"
        verbose_name_plural = "Проекты"

    def __str__(self):
        return self.name


class FinanceEntry(models.Model):
    """Выручка или затраты по проекту. Деньги хранятся в Decimal."""

    class Kind(models.TextChoices):
        REVENUE = "revenue", "Выручка"
        COST = "cost", "Затраты"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="finance_entries")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    date = models.DateField()
    comment = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-date", "-id"]
        verbose_name = "Финансовая запись"
        verbose_name_plural = "Финансовые записи"

    def __str__(self):
        return f"{self.get_kind_display()} {self.amount} ({self.project})"


class Employee(models.Model):
    """Специалист, чья загрузка учитывается. Связь с учётной записью необязательна."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="employee",
    )
    full_name = models.CharField(max_length=200)
    position = models.CharField(max_length=100, blank=True)
    hours_per_day = models.DecimalField(max_digits=4, decimal_places=2, default=8)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["full_name"]
        verbose_name = "Специалист"
        verbose_name_plural = "Специалисты"

    def __str__(self):
        return self.full_name


class TimeEntry(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="time_entries")
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="time_entries")
    date = models.DateField()
    hours = models.DecimalField(max_digits=5, decimal_places=2)
    billable = models.BooleanField(default=True, help_text="Оплачивается заказчиком")

    class Meta:
        ordering = ["-date", "-id"]
        verbose_name = "Запись времени"
        verbose_name_plural = "Учёт времени"

    def __str__(self):
        return f"{self.employee} / {self.project}: {self.hours} ч"
