from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render

from .models import AdminAccess


def _is_admin_user(user):
    return user.is_authenticated and (user.is_superuser or user.is_staff)


def _get_admin_access(user):
    access, _ = AdminAccess.objects.get_or_create(user=user)
    return access


def _has_section_access(user, section_name):
    if user.is_superuser:
        return True

    if not user.is_staff:
        return False

    access = _get_admin_access(user)
    return getattr(access, section_name, False)


def _admin_context(user):
    if not user.is_authenticated or user.is_superuser:
        return {"current_access": None}

    return {"current_access": _get_admin_access(user)}


def admin_login_view(request):
    if _is_admin_user(request.user):
        return redirect("admin_dashboard")

    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""

        if not username or not password:
            messages.error(request, "Username and password are required.")
            return render(request, "users_app/admin_login.html")

        user = authenticate(request, username=username, password=password)

        if user is None:
            messages.error(request, "Invalid username or password.")
            return render(request, "users_app/admin_login.html")

        if not user.is_active:
            messages.error(request, "This account is inactive.")
            return render(request, "users_app/admin_login.html")

        if not (user.is_staff or user.is_superuser):
            messages.error(request, "Only admin users can log in here.")
            return render(request, "users_app/admin_login.html")

        login(request, user)
        return redirect("admin_dashboard")

    return render(request, "users_app/admin_login.html")


def admin_logout_view(request):
    if request.user.is_authenticated:
        logout(request)
        messages.success(request, "You have been logged out.")

    return redirect("admin_login")


@login_required(login_url="/admin/login/")
def admin_dashboard_view(request):
    if not _is_admin_user(request.user):
        messages.error(request, "You do not have permission to access the admin area.")
        return redirect("admin_login")

    if not request.user.is_superuser and not _has_section_access(
        request.user, "can_view_dashboard"
    ):
        messages.error(request, "You do not have dashboard access.")
        return redirect("admin_logout")

    return render(
        request,
        "users_app/admin_dashboard.html",
        {
            "is_super_admin": request.user.is_superuser,
            "admin_access": _get_admin_access(request.user),
            **_admin_context(request.user),
        },
    )


@login_required(login_url="/admin/login/")
def admin_users_view(request):
    if not (
        request.user.is_superuser
        or _has_section_access(request.user, "can_manage_admins")
    ):
        messages.error(request, "You do not have access to manage admin users.")
        return redirect("admin_dashboard")

    admins = User.objects.filter(is_staff=True).order_by("username")
    return render(
        request,
        "users_app/admin_users.html",
        {"admins": admins, **_admin_context(request.user)},
    )


@login_required(login_url="/admin/login/")
def admin_user_create_view(request):
    if not (
        request.user.is_superuser
        or _has_section_access(request.user, "can_manage_admins")
    ):
        messages.error(request, "You do not have access to create admin users.")
        return redirect("admin_dashboard")

    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        email = (request.POST.get("email") or "").strip()
        password = request.POST.get("password") or ""

        if not username or not password:
            messages.error(request, "Username and password are required.")
            return render(
                request,
                "users_app/admin_user_form.html",
                _admin_context(request.user),
            )

        if User.objects.filter(username=username).exists():
            messages.error(request, "This username already exists.")
            return render(
                request,
                "users_app/admin_user_form.html",
                _admin_context(request.user),
            )

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            is_staff=True,
        )
        AdminAccess.objects.create(user=user)
        messages.success(request, "Admin user created successfully.")
        return redirect("admin_users")

    return render(
        request,
        "users_app/admin_user_form.html",
        _admin_context(request.user),
    )


@login_required(login_url="/admin/login/")
def admin_user_access_view(request, user_id):
    if not request.user.is_superuser:
        messages.error(request, "Only the super admin can update access.")
        return redirect("admin_dashboard")

    managed_user = get_object_or_404(User, id=user_id, is_staff=True)

    if managed_user.is_superuser:
        messages.info(request, "Super admin already has full access.")
        return redirect("admin_users")

    access = _get_admin_access(managed_user)

    if request.method == "POST":
        access.can_view_dashboard = bool(request.POST.get("can_view_dashboard"))
        access.can_manage_admins = bool(request.POST.get("can_manage_admins"))
        access.can_access_task_management = bool(
            request.POST.get("can_access_task_management")
        )
        access.save()
        messages.success(request, "Admin access updated successfully.")
        return redirect("admin_users")

    return render(
        request,
        "users_app/admin_user_access.html",
        {
            "managed_user": managed_user,
            "access": access,
            **_admin_context(request.user),
        },
    )
