from django.conf import settings
from django.db import models


class Perspective(models.TextChoices):
    """Четыре перспективы сбалансированной системы показателей."""

    FINANCE = "finance", "Финансы"
    CLIENTS = "clients", "Клиенты"
    PROCESSES = "processes", "Внутренние процессы"
    LEARNING = "learning", "Обучение и развитие"


class InitiativeStatus(models.TextChoices):
    PLANNED = "planned", "Запланирована"
    IN_PROGRESS = "in_progress", "В работе"
    DONE = "done", "Выполнена"
    CANCELLED = "cancelled", "Отменена"


class Goal(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    perspective = models.CharField(max_length=20, choices=Perspective.choices)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="goals",
    )
    period_start = models.DateField()
    period_end = models.DateField()
    # номер версии для оптимистической блокировки (common/versioning.py)
    version = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["period_start", "id"]
        verbose_name = "Цель"
        verbose_name_plural = "Цели"

    def __str__(self):
        return self.title


class KeyResult(models.Model):
    """Измеримый результат цели (KPI или ключевой результат OKR)."""

    goal = models.ForeignKey(Goal, on_delete=models.CASCADE, related_name="key_results")
    title = models.CharField(max_length=200)
    unit = models.CharField(max_length=20, blank=True)
    start_value = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    target_value = models.DecimalField(max_digits=14, decimal_places=2)
    current_value = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    class Meta:
        ordering = ["id"]
        verbose_name = "Ключевой результат"
        verbose_name_plural = "Ключевые результаты"

    def __str__(self):
        return self.title


class KeyResultSnapshot(models.Model):
    """История значений. Хранится отдельно от текущего значения."""

    key_result = models.ForeignKey(KeyResult, on_delete=models.CASCADE, related_name="snapshots")
    value = models.DecimalField(max_digits=14, decimal_places=2)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["recorded_at", "id"]
        verbose_name = "Снимок значения"
        verbose_name_plural = "Снимки значений"

    def __str__(self):
        return f"{self.key_result_id}: {self.value}"


class Initiative(models.Model):
    """Проект или мероприятие, которое должно сдвинуть показатель."""

    goal = models.ForeignKey(Goal, on_delete=models.CASCADE, related_name="initiatives")
    title = models.CharField(max_length=200)
    status = models.CharField(
        max_length=20, choices=InitiativeStatus.choices, default=InitiativeStatus.PLANNED
    )
    responsible = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="initiatives",
    )
    deadline = models.DateField(null=True, blank=True)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["id"]
        verbose_name = "Инициатива"
        verbose_name_plural = "Инициативы"

    def __str__(self):
        return self.title
