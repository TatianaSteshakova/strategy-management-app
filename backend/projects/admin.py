from django.contrib import admin

from .models import Employee, FinanceEntry, Project, TimeEntry

admin.site.register(Project)
admin.site.register(FinanceEntry)
admin.site.register(Employee)
admin.site.register(TimeEntry)
