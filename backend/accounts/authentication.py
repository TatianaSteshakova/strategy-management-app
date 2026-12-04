from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed


def is_expired(token):
    ttl = timedelta(hours=settings.AUTH_TOKEN_TTL_HOURS)
    return timezone.now() - token.created > ttl


class ExpiringTokenAuthentication(TokenAuthentication):
    """Обычный токен DRF, но с ограниченным сроком жизни.

    Просроченный токен из базы здесь не удаляем: запрос выполняется в
    транзакции, и после ошибки удаление всё равно откатилось бы. Старый
    токен заменяется при следующем входе (см. LoginView).
    """

    def authenticate_credentials(self, key):
        user, token = super().authenticate_credentials(key)
        if is_expired(token):
            raise AuthenticationFailed("Срок действия токена истёк. Войдите заново.")
        return user, token
