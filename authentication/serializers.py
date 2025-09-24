from rest_framework import serializers
from .models import Employee
from .models import ToDoTask
from .models import Message
from .models import LeaveRequest
from .models import Budget  
from .models import BudgetExpense
from .models import BudgetIncrementRequest
from .models import BudgetVersion
from .models import IqamaRenewalItem
from .models import MedicalInsuranceItem
from .models import BusinessTripItem

#Serializer for employee data

class EmployeeSerializer(serializers.ModelSerializer):
    access_level = serializers.SerializerMethodField()
    dashboard_role = serializers.CharField(source='dashboard_role.name', read_only=True)

    class Meta:
        model = Employee
        fields = ['id', 'username', 'email', 'employee_id', 'department', 'access_level', 'dashboard_role', 'date_joined', 'work_title', 'full_name', 'is_staff', 'total_annual_leave']
        
    def get_access_level(self, obj):
        # Return the names of the groups the user belongs to
        return ', '.join([group.name for group in obj.groups.all()]) or "No group assigned"


# Serializer for employee registration

from rest_framework_simplejwt.tokens import RefreshToken

class RegisterEmployeeSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = Employee
        fields = ['username', 'password', 'email', 'employee_id', 'department']

    def create(self, validated_data):
        user = Employee.objects.create_user(
            username=validated_data['username'],
            password=validated_data['password'],
            email=validated_data['email'],
            employee_id=validated_data['employee_id'],
            department=validated_data['department']
        )
        return user
    

#Serializer for to do task

class ToDoTaskSerializer(serializers.ModelSerializer):
    assigned_to_username = serializers.ReadOnlyField(source='assigned_to.username')
    created_by_username = serializers.ReadOnlyField(source='created_by.username')
    assigned_time = serializers.SerializerMethodField()

    class Meta:
        model = ToDoTask
        fields = ['id', 'title', 'assigned_to', 'assigned_to_username', 'created_by', 'created_by_username', 'completed', 'notified_manager', 'notified_at', 'created_at', 'assigned_time']
    
    def get_assigned_time(self, obj):
        # Format the assignment timestamp in a readable way
        return obj.created_at.strftime('%d-%m-%Y %H:%M:%S')
    

class MessageSerializer(serializers.ModelSerializer):
    sender_username = serializers.ReadOnlyField(source='sender.username')  # Show sender's username
    receiver_username = serializers.ReadOnlyField(source='receiver.username')  # Show receiver's username

    class Meta:
        model = Message
        fields = ['id', 'sender', 'sender_username', 'receiver', 'receiver_username', 'content', 'timestamp', 'is_read']   


class LeaveRequestSerializer(serializers.ModelSerializer):
    employee_name = serializers.ReadOnlyField(source='employee.full_name')
    reviewed_by_name = serializers.ReadOnlyField(source='reviewed_by.full_name')
    employee_id = serializers.ReadOnlyField(source='employee.employee_id')

    class Meta:
        model = LeaveRequest
        fields = ['id', 'employee', 'employee_id', 'employee_name', 'leave_type', 'start_date', 'end_date', 'reason', 'document', 'status', 'applied_on', 'reviewed_by', 'reviewed_by_name']
        read_only_fields = ['employee', 'status', 'applied_on', 'reviewed_by']

    def validate(self, data):
        """
        Ensure start_date and end_date are correctly formatted as date objects.
        """
        start_date = data.get("start_date")
        end_date = data.get("end_date")

        if isinstance(start_date, str):
            data["start_date"] = datetime.strptime(start_date, "%Y-%m-%d").date()
        if isinstance(end_date, str):
            data["end_date"] = datetime.strptime(end_date, "%Y-%m-%d").date()

        if data["end_date"] < data["start_date"]:
            raise serializers.ValidationError("End date cannot be earlier than start date.")

        return data
    

class BudgetIncrementRequestSerializer(serializers.ModelSerializer):
    requested_by_name = serializers.ReadOnlyField(source='requested_by.full_name')
    reviewed_by_name = serializers.ReadOnlyField(source='reviewed_by.full_name')

    class Meta:
        model = BudgetIncrementRequest
        fields = '__all__'
        read_only_fields = ['budget', 'requested_by', 'reviewed_by', 'created_at']



# serializers.py

class BudgetSerializer(serializers.ModelSerializer):
    created_by_name = serializers.ReadOnlyField(source='created_by.full_name')
    approved_by_name = serializers.ReadOnlyField(source='approved_by.full_name')
    finance_reviewer_name = serializers.ReadOnlyField(source='finance_reviewer.full_name', default=None)
    approver_name = serializers.ReadOnlyField(source='approver.full_name')
    increment_requests = BudgetIncrementRequestSerializer(many=True, read_only=True, source="increment_requests.all")
    attachment = serializers.FileField(required=False, allow_null=True)
    iqama_items = serializers.SerializerMethodField()  # Lazy loading to avoid circular import
    medicalinsurance_items = serializers.SerializerMethodField()
    business_trip_items = serializers.SerializerMethodField()


    class Meta:
        model = Budget
        fields = '__all__'
        read_only_fields = [
            'serial_number', 'remaining_budget', 'created_by',
            'is_overspent', 'approved_by', 'created_at', 'utilized_budget'
        ]

    def validate(self, data):
        errors = {}
        required_fields = ['budget_type', 'main_category', 'sub_categories']
        for field in required_fields:
            if not data.get(field):
                errors[field] = f"{field.replace('_', ' ').capitalize()} is required."
        
        sub_categories = data.get('sub_categories')
        if sub_categories and (not isinstance(sub_categories, list) or not all(isinstance(item, str) for item in sub_categories)):
            errors['sub_categories'] = "Sub-categories must be a list of strings."

        if errors:
            raise serializers.ValidationError(errors)

        return data

    def get_iqama_items(self, obj):
        from .models import IqamaRenewalItem  # 👈 Lazy import here to prevent circular import

        items = IqamaRenewalItem.objects.filter(budget=obj)
        return [
            {   "id": item.id,
                "employee_name": item.employee_name,
                "iqama_number": item.iqama_number,
                "residency_expiry": item.residency_expiry,
                "duration": item.duration,
                "amount": item.amount
            }
            for item in items
        ]
    
    def get_medicalinsurance_items(self, obj):
        from .models import MedicalInsuranceItem  # 👈 Lazy import here to prevent circular import

        items = MedicalInsuranceItem.objects.filter(budget=obj)
        return [
            {   "id": item.id,
                "plan_type": item.plan_type,
                "cost_per_employee": item.cost_per_employee,
                "number_of_employees": item.number_of_employees,
                "total_cost": item.total_cost               
            }
            for item in items
        ]
    
    def get_business_trip_items(self, obj):
        from .models import BusinessTripItem
        items = BusinessTripItem.objects.filter(budget=obj)
        return [
            {
            "id": item.id,
            "details": item.details,
            "department": item.department,
            "name": item.name,
            "amount": float(item.amount),
            "paid": float(item.paid),
            "remaining": float(item.remaining),
            "date_from": item.date_from,
            "date_to": item.date_to,
            "no_of_days": item.no_of_days,
            "note": item.note,
        }
            for item in items
        ]
    
        




class BudgetExpenseSerializer(serializers.ModelSerializer):
    created_by_name = serializers.ReadOnlyField(source='created_by.full_name')

    class Meta:
        model = BudgetExpense
        fields = '__all__'
        read_only_fields = ['budget', 'created_by', 'spent_on']



class BudgetVersionSerializer(serializers.ModelSerializer):
    modified_by_name = serializers.ReadOnlyField(source='modified_by.full_name')
    version_label = serializers.SerializerMethodField()

    class Meta:
        model = BudgetVersion
        fields = ['id', 'budget_request', 'modified_by', 'modified_by_name', 'version_number', 'version_label', 'changes', 'created_at']
        read_only_fields = ['id', 'budget_request', 'modified_by', 'version_number', 'created_at']

    def get_version_label(self, obj):
        """Returns a human-readable version label."""
        version_labels = {
            1: "Original Submission",
            2: "Finance Review",
            3: "CEO Final Approval"
        }
        return version_labels.get(obj.version_number, "Unknown Version")
    
#Iqama Srializer
class IqamaRenewalItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = IqamaRenewalItem
        fields = '__all__'
        read_only_fields = ['budget']  # Budget will be assigned via URL in the view


#Medical Insurance Serializer
class MedicalInsuranceItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicalInsuranceItem
        fields = '__all__'
        read_only_fields = ['budget']


class BusinessTripItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessTripItem
        fields = '__all__'
        read_only_fields = ['budget']