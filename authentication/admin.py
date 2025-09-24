from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import AdminPasswordChangeForm
from .models import Employee 
from .models import Announcement
from .models import ToDoTask
from .models import Message
from .models import LeaveRequest
from .models import Budget
from .models import BudgetExpense
from .models import BudgetIncrementRequest
from .models import DashboardPermission
from .models import DashboardRole
from .models import BusinessTripItem, IqamaRenewalItem, MedicalInsuranceItem

@admin.action(description="Reset annual leave balance for selected employees")
def reset_annual_leave(modeladmin, request, queryset):
    queryset.update(total_annual_leave=30)  # ✅ Reset to default 30 days
    modeladmin.message_user(request, "Annual leave balances have been reset successfully.")


@admin.register(DashboardPermission)
class DashboardPermissionAdmin(admin.ModelAdmin):
    list_display = ('code', 'description')
    search_fields = ('code', 'description')


@admin.register(DashboardRole)
class DashboardRoleAdmin(admin.ModelAdmin):
    list_display = ('name',)
    filter_horizontal = ('permissions',)  # This makes permissions easy to select in a multi-select box.



@admin.register(Employee)
class EmployeeAdmin(UserAdmin):
    # Fields to display in the admin panel
    list_display = ('id', 'username', 'email', 'employee_id', 'department', 'work_title', 'dashboard_role', 'full_name','is_staff', 'is_active', 'total_annual_leave')
    search_fields = ('username', 'email', 'employee_id', 'full_name')
    ordering = ('username',)

    # Read-only fields
    readonly_fields = ('last_login',)

    # Add 'access_level' to the admin form
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('full_name', 'email', 'employee_id', 'department', 'work_title', 'groups', 'avatar', 'dashboard_role')}),  # Include 'access_level'
        ('Permissions', {'fields': ('is_staff', 'is_active', 'is_superuser', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )

    def get_access_level(self, obj):
        return ', '.join([group.name for group in obj.groups.all()]) or "No group assigned"
    get_access_level.short_description = 'Access Level'


    actions = [reset_annual_leave]

    

    # Add an action to reset the password
    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path(
                '<id>/password/',
                self.admin_site.admin_view(self.change_password_view),
                name='employee_change_password',
            ),
        ]
        return custom_urls + urls

    def change_password_view(self, request, id):
        from django.shortcuts import render, get_object_or_404
        from django.http import HttpResponseRedirect
        from django.urls import reverse
        from django.utils.translation import gettext_lazy as _

        employee = get_object_or_404(Employee, pk=id)

        if request.method == 'POST':
            form = AdminPasswordChangeForm(employee, request.POST)
            if form.is_valid():
                form.save()
                self.message_user(request, _('Password changed successfully.'))
                return HttpResponseRedirect(reverse('admin:authentication_employee_changelist'))
        else:
            form = AdminPasswordChangeForm(employee)

        return render(
            request,
            'admin/auth/user/change_password.html',
            {
                'title': _('Change password: %s') % employee.username,
                'form': form,
                'is_popup': False,
                'opts': self.model._meta,
                'original': employee,
            }
        )
    
    


admin.site.register(Announcement)
admin.site.register(ToDoTask)

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'sender', 'receiver', 'content', 'timestamp', 'is_read')
    search_fields = ('sender__username', 'receiver__username', 'content')
    list_filter = ('is_read', 'timestamp')
    

admin.site.register(LeaveRequest)



@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'serial_number', 'name', 'budget_type', 'main_category', 'sub_categories_display',
        'assigned_budget', 'utilized_budget', 'is_overspent', 'remaining_budget',
        'status', 'created_by', 'approver', 'approved_by', 'created_at'
    )
    list_filter = ('budget_type', 'main_category', 'status', 'is_overspent')
    search_fields = ('serial_number', 'name', 'main_category', 'sub_category')
    readonly_fields = ('serial_number', 'remaining_budget',)

    actions = ['approve_budget', 'reject_budget']

    @admin.action(description="Approve selected budgets")
    def approve_budget(self, request, queryset):
        for budget in queryset:
            if budget.status != 'approved':
                budget.status = 'approved'
                budget.approved_by = request.user
                budget.save()
        self.message_user(request, "Selected budgets have been approved.")

    @admin.action(description="Reject selected budgets")
    def reject_budget(self, request, queryset):
        for budget in queryset:
            if budget.status != 'rejected':
                budget.status = 'rejected'
                budget.approved_by = None
                budget.save()
        self.message_user(request, "Selected budgets have been rejected.")
    
    def sub_categories_display(self, obj):
        return ", ".join(obj.sub_categories)
    sub_categories_display.short_description = 'Sub-Categories'


@admin.register(BudgetExpense)
class BudgetExpenseAdmin(admin.ModelAdmin):
    list_display = ('description', 'amount', 'spent_on', 'budget', 'created_by')
    list_filter = ('spent_on', 'budget')
    search_fields = ('description', 'budget__serial_number')


@admin.register(BudgetIncrementRequest)
class BudgetIncrementRequestAdmin(admin.ModelAdmin):
    list_display = (
       'id', 'budget', 'requested_by', 'requested_amount',
        'status', 'reviewed_by', 'created_at'
    )
    list_filter = ('status', 'created_at')
    search_fields = ('budget__serial_number', 'requested_by__username')
    readonly_fields = ('created_at', 'requested_by', 'budget')

    actions = ['approve_increment', 'reject_increment']

    @admin.action(description="Approve selected increment requests")
    def approve_increment(self, request, queryset):
        for increment in queryset:
            if increment.status == 'pending':
                increment.status = 'approved'
                increment.reviewed_by = request.user

                # Apply the increment to the assigned budget directly
                increment.budget.assigned_budget += increment.requested_amount
                increment.budget.save()

                increment.save()
        self.message_user(request, "Selected increment requests have been approved and budgets updated.")

    @admin.action(description="Reject selected increment requests")
    def reject_increment(self, request, queryset):
        for increment in queryset:
            if increment.status == 'pending':
                increment.status = 'rejected'
                increment.reviewed_by = request.user
                increment.save()
        self.message_user(request, "Selected increment requests have been rejected.")



@admin.register(IqamaRenewalItem)
class IqamaRenewalItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'budget', 'employee_name', 'iqama_number', 'residency_expiry', 'duration', 'amount', 'created_at')
    search_fields = ('employee_name', 'iqama_number')

@admin.register(MedicalInsuranceItem)
class MedicalInsuranceItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'budget', 'plan_type', 'cost_per_employee', 'number_of_employees', 'total_cost', 'created_at')
    search_fields = ('plan_type',)




@admin.register(BusinessTripItem)
class BusinessTripItemAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'budget', 'name', 'department', 'details', 'number_of_days_display',
        'amount', 'date_from', 'date_to', 'note', 'created_at'
    )

    def number_of_days_display(self, obj):
        return obj.number_of_days()
    number_of_days_display.short_description = 'No. of Days'
