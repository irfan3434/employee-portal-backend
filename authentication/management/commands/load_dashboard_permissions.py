from django.core.management.base import BaseCommand
from authentication.models import DashboardPermission

PERMISSIONS = [
    {"code": "view_self_profile", "description": "View own employee profile"},
    {"code": "update_employee", "description": "Update employee details"},
    {"code": "view_all_employees", "description": "View all employees in the system"},
    {"code": "delete_employee", "description": "Remove employee from system"},
    {'code': 'view_announcements', 'description': 'Can view announcements'},
    {'code': 'add_announcements', 'description': 'Can add new announcements'},
    {'code': 'delete_announcements', 'description': 'Can delete announcements'},
    {'code': 'add_user', 'description': 'Can add new employees'},
    {'code': 'delete_user', 'description': 'Can remove employees'},
    {"code": "view_own_leave_requests", "description": "View own leave requests"},
    {"code": "view_assigned_leave_requests", "description": "View leave requests assigned to you"},
    {"code": "request_leave", "description": "Submit a leave request"},
    {"code": "approve_leave", "description": "Approve/reject leave requests"},
    {"code": "download_leave_report", "description": "Generate leave report"},
    {"code": "delete_own_leave_request", "description": "Delete your own pending leave request"},
    {"code": "view_staff_list", "description": "View staff list for selecting reviewers"},
    {"code": "view_budget", "description": "View all budgets"},
    {"code": "submit_budget", "description": "Submit a new budget"},
    {"code": "edit_budget", "description": "Edit an existing budget"},
    {"code": "delete_budget", "description": "Delete a budget"},
    {"code": "approve_budget", "description": "Approve/reject budgets"},
    {"code": "log_budget_expense", "description": "Log expenses to approved budgets"},
    {"code": "request_budget_increment", "description": "Request budget increment"},
    {"code": "approve_budget_increment", "description": "Approve/reject budget increment request"},
    {"code": "view_tasks", "description": "Can view tasks"},
    {"code": "assign_task", "description": "Can create & assign tasks"},
    {"code": "mark_task_complete", "description": "Can mark task as completed"},
    {"code": "delete_task", "description": "Can delete tasks"},
    {"code": "notify_task_completion", "description": "Can notify manager of task completion"},
    {"code": "send_message", "description": "Can send internal messages"},
    {"code": "view_messages", "description": "Can view inbox and sent messages"},
    {"code": "mark_message_read", "description": "Can mark received messages as read"},
    {"code": "delete_message", "description": "Can delete own messages (sent/received)"},
    {"code": "view_budget_versions", "description": "View budget version history"},
    {"code": "modify_budget_versions", "description": "Modify budget versions"},
    {"code": "view_iqama_renewals", "description": "Can view Iqama Renewal details on budget card"},
    {"code": "submit_iqama_renewals", "description": "Can submit new Iqama Renewal items to approved budget"},
    {"code": "modify_iqama_renewals", "description": "Can edit or update existing Iqama Renewal items"},
    {"code": "view_medical_insurance", "description": "Can view Medical Insurance details on budget card"},
    {"code": "submit_medical_insurance", "description": "Can submit new Medical Insurance items to approved budget"},
    {"code": "modify_medical_insurance", "description": "Can edit or update existing Medical Insurance items"},
    {"code": "view_business_trip", "description": "Can view Business Trip details on budget card"},
    {"code": "submit_business_trip", "description": "Can submit new Business Trip items to approved budget"},
    {"code": "modify_business_trip", "description": "Can edit or update existing Business Trip items"},


]

class Command(BaseCommand):
    help = 'Loads predefined Dashboard Permissions into the database'

    def handle(self, *args, **kwargs):
        for perm in PERMISSIONS:
            DashboardPermission.objects.get_or_create(code=perm['code'], defaults={'description': perm['description']})
        self.stdout.write(self.style.SUCCESS('Dashboard Permissions loaded successfully!'))
