from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import AuditLog, Profile, Role

User = get_user_model()


def check_password(password, user=None):
    try:
        validate_password(password, user)
    except DjangoValidationError as exc:
        raise serializers.ValidationError({"password": list(exc.messages)})


class UserSerializer(serializers.ModelSerializer):
    role = serializers.ChoiceField(choices=Role.choices, source="profile.role")
    password = serializers.CharField(write_only=True, required=False, trim_whitespace=False)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "is_active",
            "role",
            "password",
        ]

    def create(self, validated_data):
        role = validated_data.pop("profile")["role"]
        password = validated_data.pop("password", None)
        if not password:
            raise serializers.ValidationError({"password": "Укажите пароль."})
        user = User(**validated_data)
        check_password(password, user)
        user.set_password(password)
        user.save()
        Profile.objects.update_or_create(user=user, defaults={"role": role})
        # перечитываем, иначе у user останется закешированный профиль из сигнала
        return User.objects.select_related("profile").get(pk=user.pk)

    def update(self, instance, validated_data):
        profile_data = validated_data.pop("profile", None)
        password = validated_data.pop("password", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if password:
            check_password(password, instance)
            instance.set_password(password)
        instance.save()
        if profile_data:
            Profile.objects.update_or_create(user=instance, defaults=profile_data)
        return User.objects.select_related("profile").get(pk=instance.pk)


class AuditLogSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField()

    class Meta:
        model = AuditLog
        fields = ["id", "created_at", "user", "action", "object_type", "object_id", "description"]
