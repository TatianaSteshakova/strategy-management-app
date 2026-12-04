from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import Role


def get_role(user):
    """Роль пользователя строкой или None, если роли нет."""
    if user is None or not user.is_authenticated:
        return None
    if user.is_superuser:
        return Role.ADMIN.value
    profile = getattr(user, "profile", None)
    return profile.role if profile else None


class RolePermission(BasePermission):
    """Доступ по ролям.

    На вьюхе задаются два кортежа: read_roles (кто может читать) и
    write_roles (кто может менять). Проверка идёт на сервере при каждом
    запросе, скрытая кнопка в интерфейсе защитой не считается.
    """

    message = "Для вашей роли это действие недоступно."

    def has_permission(self, request, view):
        role = get_role(request.user)
        if role is None:
            return False
        allowed = view.read_roles if request.method in SAFE_METHODS else view.write_roles
        return role in allowed
