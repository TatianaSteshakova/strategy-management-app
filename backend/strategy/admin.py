from django.contrib import admin

from .models import Goal, Initiative, KeyResult, KeyResultSnapshot


class KeyResultInline(admin.TabularInline):
    model = KeyResult
    extra = 0


@admin.register(Goal)
class GoalAdmin(admin.ModelAdmin):
    list_display = ("title", "perspective", "owner", "period_start", "period_end", "version")
    list_filter = ("perspective",)
    inlines = [KeyResultInline]


@admin.register(Initiative)
class InitiativeAdmin(admin.ModelAdmin):
    list_display = ("title", "goal", "status", "responsible", "deadline")
    list_filter = ("status",)


@admin.register(KeyResultSnapshot)
class KeyResultSnapshotAdmin(admin.ModelAdmin):
    list_display = ("key_result", "value", "recorded_at")
