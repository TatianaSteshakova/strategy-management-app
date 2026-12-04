from rest_framework import serializers

from common.versioning import VersionedSerializer

from .models import Employee, FinanceEntry, Project, TimeEntry


class ProjectSerializer(VersionedSerializer):
    class Meta:
        model = Project
        fields = ["id", "name", "client", "manager", "status", "start_date", "end_date", "version"]

    def validate(self, attrs):
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start and end and end < start:
            raise serializers.ValidationError({"end_date": "Окончание раньше начала."})
        return attrs


class FinanceEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = FinanceEntry
        fields = ["id", "project", "kind", "amount", "date", "comment"]

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Сумма должна быть больше нуля.")
        return value


class EmployeeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Employee
        fields = ["id", "user", "full_name", "position", "hours_per_day", "is_active"]

    def validate_hours_per_day(self, value):
        if value <= 0 or value > 24:
            raise serializers.ValidationError("Рабочих часов в день: больше 0 и не больше 24.")
        return value


class TimeEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = TimeEntry
        fields = ["id", "employee", "project", "date", "hours", "billable"]

    def validate_hours(self, value):
        if value <= 0 or value > 24:
            raise serializers.ValidationError("Часы должны быть больше 0 и не больше 24.")
        return value
