from .models import AuditLog


def write(user, action, instance, description="", object_id=None):
    """Одна запись в журнал аудита."""
    if object_id is None:
        object_id = instance.pk
    AuditLog.objects.create(
        user=user if getattr(user, "is_authenticated", False) else None,
        action=action,
        object_type=instance._meta.label,
        object_id=str(object_id) if object_id is not None else "",
        description=(description or str(instance))[:255],
    )


class AuditMixin:
    """Примесь для вьюсетов: пишет в журнал создание, правку и удаление.

    Ставить нужно перед ModelViewSet, иначе super() не дойдёт до нашего кода.
    """

    def perform_create(self, serializer):
        super().perform_create(serializer)
        write(self.request.user, "create", serializer.instance)

    def perform_update(self, serializer):
        super().perform_update(serializer)
        write(self.request.user, "update", serializer.instance)

    def perform_destroy(self, instance):
        # после delete() у объекта пропадает pk, поэтому запоминаем заранее
        object_id = instance.pk
        description = str(instance)
        super().perform_destroy(instance)
        write(
            self.request.user,
            "delete",
            instance,
            description=description,
            object_id=object_id,
        )
