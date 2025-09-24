from django.contrib.auth.models import AbstractUser, Group, Permission
from django.db import models
from django.conf import settings  # Import settings to reference AUTH_USER_MODEL
from django.utils.timezone import now
from django.core.validators import FileExtensionValidator
from django.core.exceptions import ValidationError
from datetime import datetime
from django.db.models import JSONField



class DashboardPermission(models.Model):
    code = models.CharField(max_length=50, unique=True)
    description = models.CharField(max_length=255)

    def __str__(self):
        return self.description


class DashboardRole(models.Model):
    name = models.CharField(max_length=50, unique=True)
    permissions = models.ManyToManyField(DashboardPermission)

    def __str__(self):
        return self.name


class Employee(AbstractUser):
    ACCESS_LEVEL_CHOICES = [
        ('basic', 'Basic'),
        ('advanced', 'Advanced'),
        ('admin', 'Admin'),
    ]
    employee_id = models.CharField(max_length=20, unique=True)
    department = models.CharField(max_length=50)
    access_level = models.CharField(max_length=10, choices=ACCESS_LEVEL_CHOICES, default='basic')
    work_title = models.CharField(max_length=100, null=True, blank=True)
    avatar = models.ImageField(upload_to='avatars/', default='avatars/default.jpg')
    full_name = models.CharField(max_length=150, null=True, blank=True)
    dashboard_role = models.ForeignKey(
        DashboardRole,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employees'
    )

    total_annual_leave = models.IntegerField(default=30)
    total_sick_leave_count = models.IntegerField(default=0)
    total_casual_leave_count = models.IntegerField(default=0)

    groups = models.ManyToManyField(
        Group,
        related_name="employee_groups",
        blank=True
    )
    user_permissions = models.ManyToManyField(
        Permission,
        related_name="employee_user_permissions",
        blank=True
    )

    def save(self, *args, **kwargs):
        if not self.full_name:
            self.full_name = f"{self.first_name} {self.last_name}".strip()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.username} ({self.department})"



class Announcement(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, blank=True, 
        related_name="announcements"
    )
    def __str__(self):
        return self.title


class ToDoTask(models.Model):
    title = models.CharField(max_length=255)
    assigned_to = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, related_name="assigned_tasks")
    created_by = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, related_name="created_tasks")
    completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    notified_manager = models.BooleanField(default=False)  # Tracks if user notified manager
    notified_at = models.DateTimeField(null=True, blank=True)  # Timestamp of notification

    def __str__(self):
        return f"Task: {self.title} | Assigned to: {self.assigned_to.full_name if self.assigned_to else 'Unassigned'} | Status: {'✅ Completed' if self.completed else '⏳ Pending'}"



class Message(models.Model):
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_messages")
    receiver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="received_messages")
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)  # Track if the message has been read

    def mark_as_read(self):
        """ Mark the message as read and save it """
        self.is_read = True
        self.save()

    def __str__(self):
        return f"From {self.sender.username} to {self.receiver.username}: {self.content[:30]}..."


def validate_file_size(value):
    if value.size > 2 * 1024 * 1024:  # 2MB limit
        raise ValidationError("File size must be less than 2MB.")


class LeaveRequest(models.Model):
    LEAVE_TYPES = [
        ('sick', 'Sick Leave'),
        ('casual', 'Casual Leave'),
        ('annual', 'Annual Leave'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    employee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="leave_requests")
    leave_type = models.CharField(max_length=20, choices=LEAVE_TYPES)
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(blank=True, null=True)  # Leave reason
    document = models.FileField(upload_to='leave_documents/', blank=True, null=True, validators=[
        FileExtensionValidator(allowed_extensions=['pdf', 'jpg', 'jpeg', 'png']),
        validate_file_size
    ])  # Optional document upload
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    applied_on = models.DateTimeField(default=now)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="reviewed_leaves")

    def save(self, *args, **kwargs):
        if isinstance(self.start_date, str):
            self.start_date = datetime.strptime(self.start_date, "%Y-%m-%d").date()
        if isinstance(self.end_date, str):
            self.end_date = datetime.strptime(self.end_date, "%Y-%m-%d").date()

        days_requested = (self.end_date - self.start_date).days + 1
        print(f"DEBUG: Calculating Leave - Start: {self.start_date}, End: {self.end_date}, Days: {days_requested}")

        if self.pk:
             previous_leave = LeaveRequest.objects.get(pk=self.pk)
             print(f"DEBUG: Previous Status for Leave ID {self.pk}: {previous_leave.status}")
        else:
             previous_leave = None

        print(f"DEBUG: Current Status: {self.status}")

    # Ensure leave deduction only happens when transitioning from "pending" to "approved"
        if self.status == 'approved' and (previous_leave is None or previous_leave.status != 'approved'):
           print(f"DEBUG: Before Deduction - Employee {self.employee.full_name} Balance: {self.employee.total_annual_leave}")

           if self.leave_type == 'annual' and self.employee.total_annual_leave >= days_requested:
               self.employee.total_annual_leave -= days_requested
               print(f"DEBUG: After Deduction - Employee {self.employee.full_name} Balance: {self.employee.total_annual_leave}")
           else:
               print("DEBUG: Not enough balance to approve the leave or invalid type.")

           self.employee.save()

        super().save(*args, **kwargs)


    def __str__(self):
        return f"{self.employee.username} - {self.leave_type} ({self.status})"










#Budget Section






class Budget(models.Model):
 
    STATUS_CHOICES = [
        ('pending_finance', 'Pending Finance Review'),
        ('pending_ceo', 'Pending CEO Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    serial_number = models.CharField(max_length=50, unique=True, editable=False)
    name = models.CharField(max_length=255)
    assigned_budget = models.DecimalField(max_digits=12, decimal_places=2)
    utilized_budget = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    remaining_budget = models.DecimalField(max_digits=12, decimal_places=2, default=0, editable=False)
    attachment = models.FileField(upload_to='budget_attachments/', null=True, blank=True)
    month = models.CharField(max_length=3, choices=[
        ('JAN', 'January'), ('FEB', 'February'), ('MAR', 'March'),
        ('APR', 'April'), ('MAY', 'May'), ('JUN', 'June'),
        ('JUL', 'July'), ('AUG', 'August'), ('SEP', 'September'),
        ('OCT', 'October'), ('NOV', 'November'), ('DEC', 'December')
    ],
    default='JAN'
    )
    fortnight = models.CharField(max_length=20, choices=[
        ('1sthalf', 'First Half (1st–15th)'), 
        ('2ndhalf', 'Second Half (16th–End)')
    ],
    default='1sthalf'
    )

    budget_type = models.CharField(max_length=20, choices=[
        ('monthly', 'Monthly Budget'),
        ('temporary', 'Temporary Budget')
        ], default='monthly')
    
    MAIN_CATEGORY_CHOICES = [
        ('human_resources', 'Human Resources'),
        ('logistics', 'Logistics'),
        ('government_services', 'Government Services'),
        ('information_technology', 'Information Technology'),
        ('worksite_expenses', 'Worksite Expenses'),
        ('legal_expenses', 'Legal Expenses'), 
    ]

    main_category = models.CharField(max_length=50, choices=MAIN_CATEGORY_CHOICES, blank=True, null=True)
    sub_categories = models.JSONField(default=list, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    finance_reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="finance_reviewed_budgets")
    approver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="budgets_to_approve")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_budgets")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending_finance')
    created_at = models.DateTimeField(auto_now_add=True)
    is_overspent = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        from .models import IqamaRenewalItem, MedicalInsuranceItem, BusinessTripItem    # 👈 Safe local import
        
        if not self.serial_number:
            year = datetime.now().year
            month_str = self.month.upper() if self.month else "UNK"
            half = self.fortnight if self.fortnight else "UnknownHalf"
            category_code = self.main_category.upper() if self.main_category else "GEN"
            
            count = Budget.objects.filter(
                month=self.month,
                fortnight=self.fortnight,
                main_category=self.main_category,
                created_at__year=year
            ).count() + 1
            
            self.serial_number = f"BUDG-{month_str}-{half}-{year}"
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if not is_new:
            iqama_total = sum(
                item.amount for item in IqamaRenewalItem.objects.filter(budget=self)
            )

            insurance_total = sum(
            item.total_cost for item in MedicalInsuranceItem.objects.filter(budget=self)
            )

            business_trip_total = sum(
            item.amount for item in BusinessTripItem.objects.filter(budget=self)
            )

            self.assigned_budget = iqama_total + insurance_total + business_trip_total           
            self.remaining_budget = self.assigned_budget - self.utilized_budget
            self.is_overspent = self.utilized_budget > self.assigned_budget

            super().save(update_fields=["assigned_budget", "remaining_budget", "is_overspent"])




    def __str__(self):
        return f"{self.serial_number} - {self.name} - {self.main_category} (Assigned: {self.assigned_budget}, Used: {self.utilized_budget})"



class BudgetExpense(models.Model):
    budget = models.ForeignKey(Budget, on_delete=models.CASCADE, related_name="expenses")
    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    spent_on = models.DateField(auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    invoice = models.FileField(upload_to='expense_invoices/', null=True, blank=True)

    def __str__(self):
        return f"{self.description} - {self.amount} (Budget: {self.budget.serial_number})"



class BudgetIncrementRequest(models.Model):
    budget = models.ForeignKey(Budget, on_delete=models.CASCADE, related_name='increment_requests')
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    requested_amount = models.DecimalField(max_digits=12, decimal_places=2)
    reason = models.TextField()
    status = models.CharField(max_length=10, choices=[('pending', 'Pending'), ('approved', 'Approved'), ('rejected', 'Rejected')], default='pending')
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_budget_increments")
    created_at = models.DateTimeField(auto_now_add=True)




class BudgetVersion(models.Model):
    VERSION_CHOICES = [
        (1, 'Original Submission'),
        (2, 'Finance Review'),
        (3, 'CEO Final Approval'),
    ]
    
    budget_request = models.ForeignKey('Budget', on_delete=models.CASCADE, related_name='versions')
    modified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    version_number = models.IntegerField(choices=VERSION_CHOICES)
    changes = models.JSONField(default=dict)  # Stores modified fields (old and new values)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Version {self.version_number} for Budget {self.budget_request.serial_number} (Modified by {self.modified_by})"





#Iqama Renewal Model
class IqamaRenewalItem(models.Model):
    budget = models.ForeignKey('Budget', on_delete=models.CASCADE, related_name='iqama_items')
    employee_name = models.CharField(max_length=255)
    iqama_number = models.BigIntegerField()  # Always numeric
    residency_expiry = models.DateField()
    duration = models.CharField(max_length=100)  # e.g., "1 Year", "6 Months"
    amount = models.DecimalField(max_digits=12, decimal_places=2)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Iqama Renewal for {self.employee_name} - {self.iqama_number}"


#Medical Insurance Model
class MedicalInsuranceItem(models.Model):
    budget = models.ForeignKey('Budget', on_delete=models.CASCADE, related_name='medical_insurance_items')
    plan_type = models.CharField(max_length=100)  # Plan A, B, C
    cost_per_employee = models.DecimalField(max_digits=10, decimal_places=2)
    number_of_employees = models.PositiveIntegerField()
    total_cost = models.DecimalField(max_digits=12, decimal_places=2)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.plan_type} - {self.number_of_employees} employees"
    

# Business Trip Model
class BusinessTripItem(models.Model):
    budget = models.ForeignKey('Budget', on_delete=models.CASCADE, related_name='business_trip_items')
    details = models.TextField()
    department = models.CharField(max_length=100)
    name = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    remaining = models.DecimalField(max_digits=12, decimal_places=2, editable=False)
    date_from = models.DateField()
    date_to = models.DateField()
    no_of_days = models.PositiveIntegerField(editable=False)
    note = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        # Auto-calculate no. of days and remaining
        self.no_of_days = (self.date_to - self.date_from).days + 1
        self.remaining = self.amount - self.paid
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Business Trip for {self.name} – {self.department} – {self.details[:30]}..."
