from django.contrib import admin

from .models import Employee, Task, TaskManagementAccess, TaskUpdate, Team

admin.site.register(TaskManagementAccess)
admin.site.register(Team)
admin.site.register(Employee)
admin.site.register(Task)
admin.site.register(TaskUpdate)
