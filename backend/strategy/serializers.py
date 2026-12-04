from rest_framework import serializers

from common.numbers import decimals_to_str
from common.versioning import VersionedSerializer

from .calculations import can_move
from .models import Goal, Initiative, InitiativeStatus, KeyResult
from .services import goal_summary, key_result_percent


class GoalSerializer(VersionedSerializer):
    class Meta:
        model = Goal
        fields = [
            "id",
            "title",
            "description",
            "perspective",
            "owner",
            "period_start",
            "period_end",
            "version",
        ]

    def validate(self, attrs):
        start = attrs.get("period_start", getattr(self.instance, "period_start", None))
        end = attrs.get("period_end", getattr(self.instance, "period_end", None))
        if start and end and end < start:
            raise serializers.ValidationError(
                {"period_end": "Окончание периода раньше его начала."}
            )
        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)
        info = goal_summary(instance)
        data["progress"] = decimals_to_str(info["progress"])
        data["expected_progress"] = decimals_to_str(info["expected"])
        data["status"] = info["status"]
        return data


class KeyResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = KeyResult
        fields = ["id", "goal", "title", "unit", "start_value", "target_value", "current_value"]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["progress"] = decimals_to_str(key_result_percent(instance))
        return data


class InitiativeSerializer(VersionedSerializer):
    class Meta:
        model = Initiative
        fields = ["id", "goal", "title", "status", "responsible", "deadline", "version"]

    def validate(self, attrs):
        new_status = attrs.get("status")
        if self.instance is None:
            if new_status and new_status != InitiativeStatus.PLANNED:
                raise serializers.ValidationError(
                    {"status": "Новая инициатива создаётся в статусе «Запланирована»."}
                )
        elif new_status and not can_move(self.instance.status, new_status):
            raise serializers.ValidationError(
                {"status": f"Переход {self.instance.status} -> {new_status} недопустим."}
            )
        return attrs
