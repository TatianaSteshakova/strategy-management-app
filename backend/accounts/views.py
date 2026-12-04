from django.contrib.auth import get_user_model
from rest_framework import viewsets
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .audit import AuditMixin
from .authentication import is_expired
from .models import AuditLog, Role
from .permissions import RolePermission, get_role
from .serializers import AuditLogSerializer, UserSerializer

User = get_user_model()


class LoginView(ObtainAuthToken):
    """Вход по логину и паролю. Число попыток ограничено (scope login)."""

    # устаревший токен в заголовке не должен мешать самому входу
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        token, created = Token.objects.get_or_create(user=user)
        if not created and is_expired(token):
            token.delete()
            token = Token.objects.create(user=user)
        return Response({"token": token.key, "username": user.username, "role": get_role(user)})


class LogoutView(APIView):
    def post(self, request):
        if request.auth is not None:
            request.auth.delete()
        return Response(status=204)


class MeView(APIView):
    def get(self, request):
        return Response({"username": request.user.username, "role": get_role(request.user)})


class UserViewSet(AuditMixin, viewsets.ModelViewSet):
    """Учётные записи. Только администратор; удаление отключено (учётку отключают)."""

    queryset = User.objects.select_related("profile").order_by("id")
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, RolePermission]
    read_roles = (Role.ADMIN,)
    write_roles = (Role.ADMIN,)
    http_method_names = ["get", "post", "put", "patch", "head", "options"]


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related("user")
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, RolePermission]
    read_roles = (Role.ADMIN, Role.DIRECTOR)
    write_roles = ()
