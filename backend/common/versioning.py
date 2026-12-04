"""Оптимистическая блокировка записей.

Два руководителя открыли одну цель. Первый сохранил, второй сохраняет
позже, и без защиты его запись молча затёрла бы чужие правки. Поэтому
у записи есть номер версии: клиент присылает ту версию, которую видел,
и если в базе уже другая, отвечаем 409.
"""
from django.db import transaction
from rest_framework import serializers, status
from rest_framework.exceptions import APIException


class VersionConflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Запись уже изменили. Обновите данные и повторите правку."
    default_code = "version_conflict"


class VersionedSerializer(serializers.ModelSerializer):
    """Базовый сериализатор для моделей с полем version."""

    version = serializers.IntegerField(required=False, min_value=1)

    def create(self, validated_data):
        validated_data.pop("version", None)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        sent = validated_data.pop("version", None)
        if sent is None:
            raise serializers.ValidationError(
                {"version": "Передайте версию записи, которую вы редактировали."}
            )
        with transaction.atomic():
            # блокируем строку на время проверки и записи
            fresh = type(instance).objects.select_for_update().get(pk=instance.pk)
            if fresh.version != sent:
                raise VersionConflict()
            validated_data["version"] = sent + 1
            return super().update(fresh, validated_data)
