from django.urls import path

from . import views

urlpatterns = [
    path("admin/login/", views.admin_login_view, name="admin_login"),
    path("admin/logout/", views.admin_logout_view, name="admin_logout"),
    path("admin/dashboard/", views.admin_dashboard_view, name="admin_dashboard"),
    path("admin/users/", views.admin_users_view, name="admin_users"),
    path("admin/users/create/", views.admin_user_create_view, name="admin_user_create"),
    path(
        "admin/users/<int:user_id>/access/",
        views.admin_user_access_view,
        name="admin_user_access",
    ),
]
