from django.urls import path

from . import views

urlpatterns = [
    path("admin/dashboard/", views.task_dashboard_view, name="task_dashboard"),
    path("admin/access/", views.task_access_list_view, name="task_access_list"),
    path(
        "admin/access/<int:user_id>/",
        views.task_access_update_view,
        name="task_access_update",
    ),
    path("admin/teams/", views.team_list_create_view, name="team_list"),
    path("admin/employees/", views.employee_list_create_view, name="employee_list"),
    path("admin/tasks/", views.task_list_view, name="task_list"),
    path("admin/tasks/create/", views.task_create_view, name="task_create"),
    path("admin/tasks/<int:task_id>/", views.task_detail_view, name="task_detail"),
    path("admin/reports/", views.report_view, name="task_reports"),
]
