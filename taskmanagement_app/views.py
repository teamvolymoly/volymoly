from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .models import Employee, Task, TaskManagementAccess, TaskUpdate, Team


def _is_admin_user(user):
    return user.is_authenticated and (user.is_superuser or user.is_staff)


def _get_task_access(user):
    access, _ = TaskManagementAccess.objects.get_or_create(user=user)
    return access


def _has_task_permission(user, field_name):
    if user.is_superuser:
        return True

    if not user.is_staff:
        return False

    access = _get_task_access(user)
    return getattr(access, field_name, False)


def _task_context(user):
    if not user.is_authenticated or user.is_superuser:
        return {"task_access": None}

    return {"task_access": _get_task_access(user)}


def _task_portal_allowed(user):
    return user.is_superuser or _has_task_permission(user, "can_access_portal")


@login_required(login_url="/admin/login/")
def task_dashboard_view(request):
    if not _is_admin_user(request.user):
        messages.error(request, "You do not have task app access.")
        return redirect("admin_login")

    if not _task_portal_allowed(request.user):
        messages.error(request, "Task management access is not enabled for your account.")
        return redirect("admin_dashboard")

    today = timezone.localdate()
    context = {
        "team_count": Team.objects.count(),
        "employee_count": Employee.objects.count(),
        "task_count": Task.objects.count(),
        "open_task_count": Task.objects.exclude(status="completed").count(),
        "completed_task_count": Task.objects.filter(status="completed").count(),
        "overdue_task_count": Task.objects.exclude(status="completed").filter(
            due_date__isnull=False,
            due_date__lt=today,
        ).count(),
    }
    context.update(_task_context(request.user))
    return render(request, "taskmanagement_app/dashboard.html", context)


@login_required(login_url="/admin/login/")
def task_access_list_view(request):
    if not request.user.is_superuser:
        messages.error(request, "Only the super admin can manage task app access.")
        return redirect("task_dashboard")

    admins = User.objects.filter(is_staff=True).order_by("username")
    return render(
        request,
        "taskmanagement_app/access_list.html",
        {"admins": admins, **_task_context(request.user)},
    )


@login_required(login_url="/admin/login/")
def task_access_update_view(request, user_id):
    if not request.user.is_superuser:
        messages.error(request, "Only the super admin can update task app access.")
        return redirect("task_dashboard")

    managed_user = get_object_or_404(User, id=user_id, is_staff=True)

    if managed_user.is_superuser:
        messages.info(request, "Super admin already has full task app access.")
        return redirect("task_access_list")

    access = _get_task_access(managed_user)

    if request.method == "POST":
        access.can_access_portal = bool(request.POST.get("can_access_portal"))
        access.can_manage_teams = bool(request.POST.get("can_manage_teams"))
        access.can_manage_employees = bool(request.POST.get("can_manage_employees"))
        access.can_manage_tasks = bool(request.POST.get("can_manage_tasks"))
        access.can_view_reports = bool(request.POST.get("can_view_reports"))
        access.save()
        messages.success(request, "Task app access updated successfully.")
        return redirect("task_access_list")

    return render(
        request,
        "taskmanagement_app/access_form.html",
        {"managed_user": managed_user, "access": access, **_task_context(request.user)},
    )


@login_required(login_url="/admin/login/")
def team_list_create_view(request):
    if not _task_portal_allowed(request.user):
        messages.error(request, "Task management access is not enabled for your account.")
        return redirect("admin_dashboard")

    if not _has_task_permission(request.user, "can_manage_teams"):
        messages.error(request, "You do not have permission to manage teams.")
        return redirect("task_dashboard")

    if request.method == "POST":
        name = (request.POST.get("name") or "").strip()
        code = (request.POST.get("code") or "").strip().upper()
        description = (request.POST.get("description") or "").strip()

        if not name or not code:
            messages.error(request, "Team name and code are required.")
        elif Team.objects.filter(code=code).exists():
            messages.error(request, "This team code already exists.")
        else:
            Team.objects.create(name=name, code=code, description=description)
            messages.success(request, "Team created successfully.")
            return redirect("team_list")

    teams = Team.objects.all().order_by("name")
    return render(
        request,
        "taskmanagement_app/team_list.html",
        {"teams": teams, **_task_context(request.user)},
    )


@login_required(login_url="/admin/login/")
def employee_list_create_view(request):
    if not _task_portal_allowed(request.user):
        messages.error(request, "Task management access is not enabled for your account.")
        return redirect("admin_dashboard")

    if not _has_task_permission(request.user, "can_manage_employees"):
        messages.error(request, "You do not have permission to manage employees.")
        return redirect("task_dashboard")

    teams = Team.objects.all().order_by("name")

    if request.method == "POST":
        full_name = (request.POST.get("full_name") or "").strip()
        employee_code = (request.POST.get("employee_code") or "").strip().upper()
        email = (request.POST.get("email") or "").strip()
        designation = (request.POST.get("designation") or "").strip()
        team_id = request.POST.get("team")

        if not full_name or not employee_code or not team_id:
            messages.error(request, "Employee name, code, and team are required.")
        elif Employee.objects.filter(employee_code=employee_code).exists():
            messages.error(request, "This employee code already exists.")
        else:
            team = get_object_or_404(Team, id=team_id)
            Employee.objects.create(
                full_name=full_name,
                employee_code=employee_code,
                email=email,
                designation=designation,
                team=team,
            )
            messages.success(request, "Employee created successfully.")
            return redirect("employee_list")

    employees = Employee.objects.select_related("team").order_by("full_name")
    return render(
        request,
        "taskmanagement_app/employee_list.html",
        {
            "employees": employees,
            "teams": teams,
            **_task_context(request.user),
        },
    )


@login_required(login_url="/admin/login/")
def task_list_view(request):
    if not _task_portal_allowed(request.user):
        messages.error(request, "Task management access is not enabled for your account.")
        return redirect("admin_dashboard")

    tasks = Task.objects.select_related("team", "assigned_to", "created_by").order_by(
        "-created_at"
    )
    return render(
        request,
        "taskmanagement_app/task_list.html",
        {"tasks": tasks, **_task_context(request.user)},
    )


@login_required(login_url="/admin/login/")
def task_create_view(request):
    if not _task_portal_allowed(request.user):
        messages.error(request, "Task management access is not enabled for your account.")
        return redirect("admin_dashboard")

    if not _has_task_permission(request.user, "can_manage_tasks"):
        messages.error(request, "You do not have permission to create tasks.")
        return redirect("task_dashboard")

    teams = Team.objects.all().order_by("name")
    employees = Employee.objects.select_related("team").order_by("full_name")

    if request.method == "POST":
        title = (request.POST.get("title") or "").strip()
        description = (request.POST.get("description") or "").strip()
        team_id = request.POST.get("team")
        assigned_to_id = request.POST.get("assigned_to")
        priority = request.POST.get("priority") or "medium"
        status = request.POST.get("status") or "new"
        start_date = request.POST.get("start_date")
        due_date = request.POST.get("due_date") or None
        remarks = (request.POST.get("remarks") or "").strip()

        if not title or not description or not team_id or not start_date:
            messages.error(request, "Title, description, team, and start date are required.")
        else:
            team = get_object_or_404(Team, id=team_id)
            assigned_to = None
            if assigned_to_id:
                assigned_to = get_object_or_404(Employee, id=assigned_to_id)

            task = Task.objects.create(
                title=title,
                description=description,
                team=team,
                assigned_to=assigned_to,
                priority=priority,
                status=status,
                start_date=start_date,
                due_date=due_date,
                remarks=remarks,
                created_by=request.user,
            )
            TaskUpdate.objects.create(
                task=task,
                note="Task created.",
                progress=0,
                status=task.status,
                updated_by=request.user,
            )
            messages.success(request, "Task created successfully.")
            return redirect("task_detail", task_id=task.id)

    return render(
        request,
        "taskmanagement_app/task_form.html",
        {
            "teams": teams,
            "employees": employees,
            "priority_choices": Task.PRIORITY_CHOICES,
            "status_choices": Task.STATUS_CHOICES,
            **_task_context(request.user),
        },
    )


@login_required(login_url="/admin/login/")
def task_detail_view(request, task_id):
    if not _task_portal_allowed(request.user):
        messages.error(request, "Task management access is not enabled for your account.")
        return redirect("admin_dashboard")

    task = get_object_or_404(
        Task.objects.select_related("team", "assigned_to", "created_by"),
        id=task_id,
    )

    if request.method == "POST":
        if not _has_task_permission(request.user, "can_manage_tasks"):
            messages.error(request, "You do not have permission to update tasks.")
            return redirect("task_detail", task_id=task.id)

        note = (request.POST.get("note") or "").strip()
        status = request.POST.get("status") or task.status
        progress = request.POST.get("progress") or "0"

        if not note:
            messages.error(request, "Update note is required.")
        else:
            try:
                progress_value = max(0, min(100, int(progress)))
            except ValueError:
                messages.error(request, "Progress must be a valid number.")
                return redirect("task_detail", task_id=task.id)

            task.status = status
            task.save(update_fields=["status", "updated_at"])
            TaskUpdate.objects.create(
                task=task,
                note=note,
                progress=progress_value,
                status=status,
                updated_by=request.user,
            )
            messages.success(request, "Task update saved.")
            return redirect("task_detail", task_id=task.id)

    updates = task.updates.select_related("updated_by").order_by("-created_at")
    return render(
        request,
        "taskmanagement_app/task_detail.html",
        {
            "task": task,
            "updates": updates,
            "status_choices": Task.STATUS_CHOICES,
            **_task_context(request.user),
        },
    )


@login_required(login_url="/admin/login/")
def report_view(request):
    if not _task_portal_allowed(request.user):
        messages.error(request, "Task management access is not enabled for your account.")
        return redirect("admin_dashboard")

    if not _has_task_permission(request.user, "can_view_reports"):
        messages.error(request, "You do not have permission to view reports.")
        return redirect("task_dashboard")

    team_rows = []
    for team in Team.objects.all().order_by("name"):
        total_tasks = team.tasks.count()
        completed_tasks = team.tasks.filter(status="completed").count()
        team_rows.append(
            {
                "team": team,
                "employee_count": team.employees.count(),
                "total_tasks": total_tasks,
                "completed_tasks": completed_tasks,
                "open_tasks": total_tasks - completed_tasks,
            }
        )

    return render(
        request,
        "taskmanagement_app/reports.html",
        {"team_rows": team_rows, **_task_context(request.user)},
    )
