from django.conf import settings
from django.db import models


class Role(models.TextChoices):
    DIRECTOR = "director", "Руководитель"
    MANAGER = "manager", "Менеджер проекта"
    ANALYST = "analyst", "Аналитик"
    ADMIN = "admin", "Администратор"


class Profile(models.Model):
    """Роль пользователя в системе (RBAC). Один пользователь — одна роль."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.ANALYST)

    class Meta:
        verbose_name = "Профиль"
        verbose_name_plural = "Профили"

    def __str__(self):
        return f"{self.user} ({self.get_role_display()})"


class AuditLog(models.Model):
    """Журнал действий: кто, что и над каким объектом сделал."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    action = models.CharField(max_length=20)
    object_type = models.CharField(max_length=60)
    object_id = models.CharField(max_length=40, blank=True)
    description = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Запись журнала"
        verbose_name_plural = "Журнал аудита"

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.action} {self.object_type}"
