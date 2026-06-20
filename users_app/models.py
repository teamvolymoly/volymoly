from django.conf import settings
from django.db import models


class AdminAccess(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="admin_access",
    )
    can_view_dashboard = models.BooleanField(default=True)
    can_manage_admins = models.BooleanField(default=False)
    can_access_task_management = models.BooleanField(default=False)

    def __str__(self):
        return f"Access for {self.user.username}"
    
