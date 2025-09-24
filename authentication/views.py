from django.shortcuts import render
from django.db import models
from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.utils.timezone import now, localtime
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from .serializers import EmployeeSerializer, RegisterEmployeeSerializer
from .models import Announcement
from rest_framework import status
from .models import Employee, ToDoTask, Message, LeaveRequest
from .serializers import ToDoTaskSerializer, MessageSerializer, LeaveRequestSerializer
import csv
import json
from django.http import HttpResponse
from .serializers import BudgetSerializer 
from .models import Budget, BudgetVersion, IqamaRenewalItem, MedicalInsuranceItem, BusinessTripItem
from decimal import Decimal
from .models import BudgetExpense
from .serializers import BudgetExpenseSerializer, MedicalInsuranceItemSerializer
from .serializers import BudgetIncrementRequestSerializer, BudgetIncrementRequest, IqamaRenewalItem , BusinessTripItemSerializer
from .permissions import DashboardRolePermission
from .permissions import check_dashboard_permission
from .serializers import BudgetVersionSerializer
from django.shortcuts import get_object_or_404
from django.contrib.auth.models import Group
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.db.models import Q
from authentication.serializers import IqamaRenewalItemSerializer



# Register a new employee
class RegisterEmployeeView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterEmployeeSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            refresh = RefreshToken.for_user(user)
            return Response({
                'user': EmployeeSerializer(user).data,
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            })
        return Response(serializer.errors, status=400)


# Login an employee and update last login time
class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        user = Employee.objects.filter(username=username).first()

        if user and user.check_password(password):
            # Update the last login time with timezone-aware datetime
            user.last_login = now()
            user.save()

            # Generate JWT tokens
            refresh = RefreshToken.for_user(user)
            return Response({
                "user": EmployeeSerializer(user).data,
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            })
        return Response({"error": "Invalid credentials"}, status=401)


# Fetch employee data
class EmployeeDataView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not check_dashboard_permission(request.user, 'view_self_profile'):
            return Response({'error': 'Permission denied'}, status=403)

        user = request.user
        
        # ✅ Retrieve dashboard role if assigned
        dashboard_role = user.dashboard_role.name if hasattr(user, 'dashboard_role') and user.dashboard_role else None
        
        # ✅ Retrieve assigned permissions as a list
        permissions = list(user.dashboard_role.permissions.values_list("code", flat=True)) if dashboard_role else []

        # Define accessible software based on access level
        software_links = {
            "basic": ["https://signin.jisr.net/#/login", "https://www.zoho.com/login.html"],
            "advanced": ["https://signin.jisr.net/#/login", "https://www.zoho.com/login.html"],
            "admin": ["https://signin.jisr.net/#/login", "https://www.zoho.com/login.html"],
        }

        return Response({
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "email": user.email,
            "employee_id": user.employee_id,
            "work_title": user.work_title,
            "department": user.department,
            "access_level": ', '.join([group.name for group in user.groups.all()]) or "No group assigned",
            "avatar": user.avatar.url if user.avatar else '/media/avatars/default.jpg',
            "join_date": localtime(user.date_joined).strftime('%d-%m-%Y %H:%M:%S'),
            "last_login": localtime(user.last_login).strftime('%d-%m-%Y %H:%M:%S') if user.last_login else "Never logged in",
            "software_links": software_links.get(user.access_level, []),
            "is_staff": user.is_staff,
            "total_annual_leave": user.total_annual_leave,
            "dashboard_role": dashboard_role,  # ✅ Now includes role
            "permissions": permissions  # ✅ Now includes permissions
        })


# Update employee details
class UpdateEmployeeView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, username):
        if not check_dashboard_permission(request.user, 'update_employee'):
            return Response({'error': 'Permission denied'}, status=403)
        try:
            user = Employee.objects.get(username=username)
        except Employee.DoesNotExist:
            return Response({'error': 'User not found'}, status=404)

        data = request.data
        # Update the user's details with fallback to existing values
        user.username = data.get('username', user.username)
        user.email = data.get('email', user.email)
        user.employee_id = data.get('employee_id', user.employee_id)
        user.department = data.get('department', user.department)
        user.access_level = data.get('access_level', user.access_level)

        # Ensure date_joined is timezone-aware if provided
        join_date = data.get('join_date')
        if join_date:
            user.date_joined = timezone.make_aware(timezone.datetime.strptime(join_date, '%Y-%m-%d'))

        user.save()

        # Serialize and return the updated user
        serializer = EmployeeSerializer(user)
        return Response(serializer.data)


# List all employees (only accessible by staff users)
class ListEmployeesView(APIView):
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        """
        ✅ Ensure only CEO and Manager roles can access.
        ✅ Ensure the user has 'view_all_employees' permission.
        """
        permissions = super().get_permissions()
        permissions.append(DashboardRolePermission(['CEO', 'Manager', 'Employee']))  # Enforce role-based access
        return permissions

    def get(self, request):
        # ✅ Check permission before proceeding
        if not check_dashboard_permission(request.user, 'view_all_employees'):
            return Response({'error': 'Permission denied'}, status=403)

        employees = Employee.objects.all()
        serializer = EmployeeSerializer(employees, many=True)
        return Response(serializer.data)



# Remove an employee
class RemoveEmployeeView(APIView):
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        permissions = super().get_permissions()
        permissions.append(DashboardRolePermission(['CEO']))  # Dynamically pass allowed roles
        return permissions

    def delete(self, request, employee_id):
        if not check_dashboard_permission(request.user, 'delete_employee'):
            return Response({'error': 'Permission denied'}, status=403)

        try:
            employee = Employee.objects.get(employee_id=employee_id)
            employee.delete()
            return Response({'message': 'User deleted successfully.'})
        except Employee.DoesNotExist:
            return Response({'error': 'User not found.'}, status=404)




class AnnouncementsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """ ✅ Employees & Managers can view announcements if they have permission. """
        if not check_dashboard_permission(request.user, 'view_announcements'):
            return Response({'error': 'Permission denied'}, status=403)

        announcements = Announcement.objects.all().order_by('-created_at')[:10]
        data = [
            {
                "id": announcement.id,
                "title": announcement.title,
                "content": announcement.content,
                "created_at": announcement.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                "created_by": announcement.created_by.full_name if announcement.created_by else "Unknown"
            }
            for announcement in announcements
        ]
        return Response(data)

    def post(self, request):
        """ ✅ Only Managers can create announcements (with `add_announcements` permission). """
        if not check_dashboard_permission(request.user, 'add_announcements'):
            return Response({'error': 'Permission denied'}, status=403)

        title = request.data.get("title")
        content = request.data.get("content")

        if not title or not content:
            return Response({"error": "Title and content are required."}, status=400)

        announcement = Announcement.objects.create(
            title=title,
            content=content,
            created_by=request.user  # ✅ Now this works because the field exists
        )

        return Response({
            "message": "Announcement created successfully",
            "announcement": {
                "id": announcement.id,
                "title": announcement.title,
                "content": announcement.content,
                "created_at": announcement.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                "created_by": request.user.full_name
            }
        }, status=201)

    def delete(self, request, announcement_id):
        """ ✅ Only the manager who created the announcement can delete it. """

        if not check_dashboard_permission(request.user, 'delete_announcements'):
            return Response({'error': 'Permission denied'}, status=403)

        try:
            announcement = Announcement.objects.get(id=announcement_id)

            # ✅ Ensure only the creator (manager) can delete the announcement
            if announcement.created_by != request.user:
                return Response({"error": "You can only delete announcements you created."}, status=403)

            announcement.delete()
            return Response({"message": "Announcement deleted successfully"}, status=204)

        except Announcement.DoesNotExist:
            return Response({"error": "Announcement not found."}, status=404)



# Signal to update last login time
@receiver(user_logged_in)
def update_last_login(sender, request, user, **kwargs):
    user.last_login = now()
    user.save()



#Assign todo tasks

class ToDoListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not check_dashboard_permission(request.user, 'view_tasks'):
            return Response({'error': 'Permission denied'}, status=403)

        # ✅ Show tasks created by OR assigned to the user
        tasks = ToDoTask.objects.filter(
            models.Q(created_by=request.user) | models.Q(assigned_to=request.user)
        ).distinct()

        serializer = ToDoTaskSerializer(tasks, many=True)
        return Response(serializer.data)

    def post(self, request):
        if not check_dashboard_permission(request.user, 'assign_task'):
            return Response({'error': 'Permission denied'}, status=403)

        assigned_to_id = request.data.get('assigned_to')

        try:
            assigned_to = Employee.objects.get(id=assigned_to_id)
        except Employee.DoesNotExist:
            return Response({"error": "Assigned employee not found."}, status=status.HTTP_404_NOT_FOUND)

        task = ToDoTask.objects.create(
            title=request.data.get('title'),
            assigned_to=assigned_to,
            created_by=request.user
        )
        return Response(ToDoTaskSerializer(task).data, status=status.HTTP_201_CREATED)




class ToDoTaskDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, task_id):
        """ ✅ Only the manager who assigned the task can mark it as completed. """

        if not check_dashboard_permission(request.user, 'mark_task_complete'):
            return Response({'error': 'Permission denied'}, status=403)

        try:
            task = ToDoTask.objects.get(id=task_id)

            # ✅ Ensure that only the manager who assigned the task can mark it as complete
            if task.created_by != request.user:
                return Response({"error": "Only the manager who assigned this task can mark it as completed."}, status=403)

            task.completed = request.data.get('completed', task.completed)
            task.save()
            return Response({"message": "Task marked as completed"}, status=status.HTTP_200_OK)

        except ToDoTask.DoesNotExist:
            return Response({"error": "Task not found."}, status=status.HTTP_404_NOT_FOUND)

    def delete(self, request, task_id):
        """ ✅ Only the manager who assigned the task can delete it. """

        if not check_dashboard_permission(request.user, 'delete_task'):
            return Response({'error': 'Permission denied'}, status=403)

        try:
            task = ToDoTask.objects.get(id=task_id)

            # ✅ Ensure only the manager who assigned the task can delete it
            if task.created_by != request.user:
                return Response({"error": "Only the manager who assigned this task can delete it."}, status=403)

            task.delete()
            return Response({"message": "Task deleted successfully"}, status=status.HTTP_204_NO_CONTENT)

        except ToDoTask.DoesNotExist:
            return Response({"error": "Task not found."}, status=status.HTTP_404_NOT_FOUND)

        

# Notify Task Completion View
class NotifyTaskCompletionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, task_id):
        """
        Allows the assigned user to notify the manager that the task is completed.
        """
        try:
            task = ToDoTask.objects.get(id=task_id)

            # Ensure only the assigned user can notify
            if task.assigned_to != request.user:
                return Response({"error": "Only the assigned user can notify the manager."}, status=status.HTTP_403_FORBIDDEN)

            # Mark as notified
            task.notified_manager = True
            task.notified_at = now()
            task.save()

            return Response({"message": "Manager has been notified of task completion."}, status=status.HTTP_200_OK)

        except ToDoTask.DoesNotExist:
            return Response({"error": "Task not found."}, status=status.HTTP_404_NOT_FOUND)


# 📌 View to send a new message
class SendMessageView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not check_dashboard_permission(request.user, 'send_message'):
            return Response({'error': 'Permission denied'}, status=403)

        receiver_id = request.data.get('receiver_id')
        content = request.data.get('content')

        if not receiver_id or not content:
            return Response({"error": "Receiver and content are required."}, status=400)

        try:
            receiver = Employee.objects.get(id=receiver_id)
        except Employee.DoesNotExist:
            return Response({"error": "Receiver not found."}, status=404)

        message = Message.objects.create(sender=request.user, receiver=receiver, content=content)
        return Response(MessageSerializer(message).data, status=201)
    

# 📌 View to retrieve messages (Inbox & Sent)
class MessageListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not check_dashboard_permission(request.user, 'view_messages'):
            return Response({'error': 'Permission denied'}, status=403)
        user = request.user

        received_messages = Message.objects.filter(receiver=user).order_by('-timestamp')
        sent_messages = Message.objects.filter(sender=user).order_by('-timestamp')

        received_serializer = MessageSerializer(received_messages, many=True)
        sent_serializer = MessageSerializer(sent_messages, many=True)

        return Response({
            "received_messages": received_serializer.data,
            "sent_messages": sent_serializer.data
        })


# 📌 View to mark a message as read
class MarkMessageAsReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, message_id):
        if not check_dashboard_permission(request.user, 'mark_message_read'):
            return Response({'error': 'Permission denied'}, status=403)
        try:
            message = Message.objects.get(id=message_id, receiver=request.user)
            message.mark_as_read()
            return Response({"message": "Message marked as read"}, status=status.HTTP_200_OK)
        except Message.DoesNotExist:
            return Response({"error": "Message not found or unauthorized access"}, status=status.HTTP_404_NOT_FOUND)


# Delete a Message 
class DeleteMessageView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, message_id):
        if not check_dashboard_permission(request.user, 'delete_message'):
            return Response({'error': 'Permission denied'}, status=403)
        try:
            message = Message.objects.get(id=message_id)

            # Ensure that the user can only delete their own messages (sent or received)
            if message.sender != request.user and message.receiver != request.user:
                return Response({"error": "You do not have permission to delete this message."}, status=status.HTTP_403_FORBIDDEN)

            message.delete()
            return Response({"message": "Message deleted successfully."}, status=status.HTTP_204_NO_CONTENT)

        except Message.DoesNotExist:
            return Response({"error": "Message not found."}, status=status.HTTP_404_NOT_FOUND)



# Leave Request View


class LeaveRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """ View leave requests based on RBAC permissions """

        if not any([
            check_dashboard_permission(request.user, 'view_all_leave_requests'),
            check_dashboard_permission(request.user, 'view_assigned_leave_requests'),
            check_dashboard_permission(request.user, 'view_own_leave_requests')
        ]):
            return Response({'error': 'Permission denied'}, status=403)

        # Priority: Full access > Assigned > Own
        query = Q()
        
        
        if check_dashboard_permission(request.user, 'view_all_leave_requests'):
            query |= Q()  # View all – no filters

        if check_dashboard_permission(request.user, 'view_assigned_leave_requests'):
            query |= Q(reviewed_by=request.user)
        
        if check_dashboard_permission(request.user, 'view_own_leave_requests'):
            query |= Q(employee=request.user)

        leave_requests = LeaveRequest.objects.filter(query).distinct()
        serializer = LeaveRequestSerializer(leave_requests.distinct(), many=True)
        return Response(serializer.data)

    def post(self, request):
        """ Employee submits a leave request to an assigned reviewer. """
        if not check_dashboard_permission(request.user, 'request_leave'):
            return Response({'error': 'Permission denied'}, status=403)

        user = request.user
        leave_type = request.data.get('leave_type')
        start_date = request.data.get('start_date')
        end_date = request.data.get('end_date')
        reason = request.data.get('reason', '')
        document = request.FILES.get('document', None)
        reviewed_by_id = request.data.get('reviewed_by')

        # ✅ Validate required fields
        if not leave_type or not start_date or not end_date or not reviewed_by_id:
            return Response({"error": "Missing required fields"}, status=status.HTTP_400_BAD_REQUEST)

        # ✅ Ensure reviewer exists
        try:
            reviewed_by = Employee.objects.get(id=reviewed_by_id)
        except Employee.DoesNotExist:
            return Response({"error": "Selected user not found"}, status=status.HTTP_404_NOT_FOUND)

        leave_request = LeaveRequest.objects.create(
            employee=user,
            leave_type=leave_type,
            start_date=start_date,
            end_date=end_date,
            reason=reason,
            document=document,
            reviewed_by=reviewed_by,
            status="pending"
        )

        return Response(LeaveRequestSerializer(leave_request).data, status=status.HTTP_201_CREATED)



# Accept or Reject Leave
class ApproveRejectLeaveView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, leave_id):
        if not check_dashboard_permission(request.user, 'approve_leave'):
            return Response({"error": "Permission denied"}, status=403)

        try:
            leave_request = LeaveRequest.objects.get(id=leave_id)
        except LeaveRequest.DoesNotExist:
            return Response({"error": "Leave request not found"}, status=404)

        # ✅ Check if current user is actually the assigned reviewer
        if leave_request.reviewed_by_id != request.user.id:
            return Response({"error": "You are not the assigned reviewer for this leave request"}, status=403)

        new_status = request.data.get("status")
        if new_status not in ['approved', 'rejected']:
            return Response({"error": "Invalid status"}, status=400)

        leave_request.status = new_status
        leave_request.save()

        return Response({"message": f"Leave request {new_status} successfully"})




class GenerateLeaveReport(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, employee_id):
        if not check_dashboard_permission(request.user, 'download_leave_report'):
            return Response({'error': 'Permission denied'}, status=403)
        try:
            employee = Employee.objects.get(employee_id=employee_id)
            leave_requests = LeaveRequest.objects.filter(employee=employee).order_by('start_date')

            # Set initial leave balance
            initial_annual_leave = 30  # Default balance for each employee
            remaining_annual_leaves = initial_annual_leave  # This will be updated as we process requests

            # Create CSV response
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="leave_report_{employee.username}.csv"'

            writer = csv.writer(response)
            writer.writerow([
                'Employee Name', 
                'Leave Type', 
                'Start Date', 
                'End Date', 
                'Status', 
                'Reviewed By',
                'Remaining Annual Leaves'
            ])

            for leave in leave_requests:
                # Store balance **before deduction**
                previous_balance = remaining_annual_leaves if leave.leave_type == 'annual' else "N/A"

                # Write the row using **previous balance BEFORE deduction**
                writer.writerow([
                    employee.full_name, 
                    leave.leave_type, 
                    leave.start_date, 
                    leave.end_date, 
                    leave.status, 
                    leave.reviewed_by.full_name if leave.reviewed_by else "Pending",
                    previous_balance  # ✅ Now correctly shows before deduction
                ])

                # Deduct balance **AFTER writing the row** for correct sequence
                if leave.leave_type == 'annual' and leave.status == 'approved':
                    leave_days = (leave.end_date - leave.start_date).days + 1
                    remaining_annual_leaves = max(remaining_annual_leaves - leave_days, 0)

            return response

        except Employee.DoesNotExist:
            return HttpResponse("Employee not found", status=404)


# Staff Leave Requests View
class StaffLeaveRequestsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """ Return all leave requests assigned to the logged-in staff user (approved, rejected, pending). """
        if not check_dashboard_permission(request.user, 'view_assigned_leave_requests'):
            return Response({'error': 'Permission denied'}, status=403)

        # Fetch all leave requests reviewed by the logged-in staff user
        leave_requests = LeaveRequest.objects.filter(reviewed_by=request.user)  # ✅ Removed the "pending" filter

        if not leave_requests.exists():
            return Response({"message": "No leave requests assigned to you."}, status=status.HTTP_200_OK)

        serializer = LeaveRequestSerializer(leave_requests, many=True)
        return Response(serializer.data)


# Delete Leave Requests
class DeleteLeaveRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, leave_id):
        if not check_dashboard_permission(request.user, 'delete_own_leave_request'):
            return Response({'error': 'Permission denied'}, status=403)
        try:
            leave_request = LeaveRequest.objects.get(id=leave_id, employee=request.user)

            # Only allow deletion if the request is still pending
            if leave_request.status != "pending":
                return Response({"error": "You can only delete pending leave requests."}, status=status.HTTP_403_FORBIDDEN)

            leave_request.delete()
            return Response({"message": "Leave request deleted successfully."}, status=status.HTTP_204_NO_CONTENT)

        except LeaveRequest.DoesNotExist:
            return Response({"error": "Leave request not found or you do not have permission to delete it."}, status=status.HTTP_404_NOT_FOUND)

# List Staff Users View
class ListStaffUsersView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not check_dashboard_permission(request.user, 'view_staff_list'):
            return Response({'error': 'Permission denied'}, status=403)
        eligible_users = Employee.objects.all()
        users_with_permission = [
            user for user in eligible_users 
            if check_dashboard_permission(user, 'approve_leave')
            ]
        serializer = EmployeeSerializer(users_with_permission, many=True)
        return Response(serializer.data)
    










#Budget Section










class BudgetView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    def generate_unique_serial_number(self, budget_type, main_category, month, fortnight):
        prefix = f"BUDG-{budget_type.upper()}-{main_category.upper().replace(' ', '_')}-{month.upper()}-{fortnight.upper()}-{timezone.now().year}"
        counter = 1
        serial_number = f"{prefix}-{counter:03d}"
        while Budget.objects.filter(serial_number=serial_number).exists():
            counter += 1
            serial_number = f"{prefix}-{counter:03d}"
        return serial_number


    def get(self, request, budget_id=None):
        if budget_id:
            # Fetch a specific budget
            budget = get_object_or_404(Budget, id=budget_id)

            # Enforce RBAC: Only users with permission can access budget versions
            if not check_dashboard_permission(request.user, 'view_budget_versions'):
                return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)

            # Role-Based Access: Who Can View Budget History?
            if not (
                request.user == budget.created_by  # Budget Creator
                or request.user == budget.finance_reviewer  # Finance User
                or request.user == budget.approver  # CEO
            ):
                return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)

            # Fetch Budget Versions
            versions = BudgetVersion.objects.filter(budget_request=budget).order_by('-created_at')
            serializer = BudgetVersionSerializer(versions, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        else:
            # Fetch all budgets
            if not check_dashboard_permission(request.user, 'view_budget'):
                return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)

            budgets = Budget.objects.all().order_by('-created_at')
            serializer = BudgetSerializer(budgets, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)
        
    def post(self, request):
        if not check_dashboard_permission(request.user, 'submit_budget'):
            return Response({'error': 'Permission denied'}, status=403)

        finance_id = request.data.get('finance_reviewer')
        approver_id = request.data.get('approver')

        if not finance_id or not approver_id:
            return Response({"error": "Finance Reviewer and Approver are required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            finance_user = Employee.objects.get(id=finance_id)
            approver_user = Employee.objects.get(id=approver_id)
        except Employee.DoesNotExist:
            return Response({"error": "Invalid Finance Reviewer or Approver."}, status=status.HTTP_400_BAD_REQUEST)

    # ✅ Explicitly Set Initial Status to Pending Finance Review
        serializer = BudgetSerializer(data=request.data)
        if serializer.is_valid():
            budget_type = request.data.get('budget_type')
            main_category = request.data.get('main_category')
            month = request.data.get('month')
            fortnight = request.data.get('fortnight')
            serial_number = self.generate_unique_serial_number(budget_type, main_category, month, fortnight)

            budget = serializer.save(
                created_by=request.user,
                finance_reviewer=finance_user,
                approver=approver_user,
                status='pending_finance',
                serial_number=serial_number
            )

        # ✅ Handle Iqama Renewal Items if provided
            for subcat in budget.sub_categories:
                if subcat == "Iqama Renewal":
                  iqama_data_raw = request.data.get('iqama_items')  # JSON string
                  if iqama_data_raw:
                    try:
                         iqama_items = json.loads(iqama_data_raw)
                         for item in iqama_items:
                             item_serializer = IqamaRenewalItemSerializer(data=item)
                             if item_serializer.is_valid():
                                 item_serializer.save(budget=budget)
                             else:
                                  print("❌ Iqama item validation failed:", item_serializer.errors)
                    except Exception as e:
                        print("❌ Error parsing iqama_items JSON:", e)
                elif subcat == "Medical Insurance":
                  insurance_data_raw = request.data.get('medical_insurance_items')  # JSON string
                  if insurance_data_raw:
                    try:
                         insurance_items = json.loads(insurance_data_raw)
                         for item in insurance_items:
                             item_serializer = MedicalInsuranceItemSerializer(data=item)
                             if item_serializer.is_valid():
                                 item_serializer.save(budget=budget)
                             else:
                                  print("❌ Medical insurance item validation failed:", item_serializer.errors)
                    except Exception as e:
                        print("❌ Error parsing medical_insurance_items JSON:", e)

                elif subcat == "Business Trip Allowance":
                    business_trip_data_raw = request.data.get('business_trip_items')
                    if business_trip_data_raw:
                        try:
                            business_trip_items = json.loads(business_trip_data_raw)
                            for item in business_trip_items:
                                item_serializer = BusinessTripItemSerializer(data=item)
                                if item_serializer.is_valid():
                                   item_serializer.save(budget=budget)
                                else:
                                    print("❌ Business trip item validation failed:", item_serializer.errors)
                        except Exception as e:
                            print("❌ Error parsing business_trip_items JSON:", e)

            return Response(serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


    def patch(self, request, budget_id):
        if not check_dashboard_permission(request.user, 'edit_budget'):
            return Response({'error': 'Permission denied'}, status=403)

        try:
            budget = Budget.objects.get(id=budget_id)
        except Budget.DoesNotExist:
            return Response({"error": "Budget not found"}, status=status.HTTP_404_NOT_FOUND)

        if 'utilized_budget' in request.data:
            return Response({"error": "Direct update of utilized budget is not allowed. Use expense logging endpoint instead."}, status=status.HTTP_400_BAD_REQUEST)

        #  Role-Based Restrictions 
        if request.user == budget.finance_reviewer:
            if budget.status != 'pending_finance':
                return Response({"error": "Finance can only modify budgets in 'Pending Finance Review' status."}, status=status.HTTP_403_FORBIDDEN)
            version_number = 2  # Finance Review
            new_status = 'pending_ceo'  # Move to CEO review after finance modification

        elif request.user == budget.approver:
            if budget.status != 'pending_ceo':
                return Response({"error": "CEO can only modify budgets in 'Pending CEO Review' status."}, status=status.HTTP_403_FORBIDDEN)
            version_number = 3  # CEO Final Approval
            new_status = 'approved'  # CEO approval finalizes the budget

        else:
            return Response({"error": "You do not have permission to edit this budget."}, status=status.HTTP_403_FORBIDDEN)

        # Track changes before modification
        old_data = {
            "assigned_budget": str(budget.assigned_budget),
            "name": budget.name,
            "budget_type": budget.budget_type,
            "main_category": budget.main_category,
            "status": budget.status
        }

        # Create serializer to update the budget
        serializer = BudgetSerializer(budget, data=request.data, partial=True)

        if serializer.is_valid():
            serializer.save(status=new_status)

            # Track new values after the update
            new_data = {
                "assigned_budget": str(serializer.validated_data.get("assigned_budget", budget.assigned_budget)),
                "name": serializer.validated_data.get("name", budget.name),
                "budget_type": serializer.validated_data.get("budget_type", budget.budget_type),
                "main_category": serializer.validated_data.get("main_category", budget.main_category),
                "status": serializer.validated_data.get("status", budget.status)
            }

            # Determine what changed
            changes = {
                key: {"from": old_data[key], "to": new_data[key]}
                for key in old_data if old_data[key] != new_data[key]
            }

            # Debugging: Print changes to confirm modifications exist
            print("Changes Detected:", changes)

            # Save changes only if modifications were made
            if changes:
                created_version = BudgetVersion.objects.create(
                    budget_request=budget,
                    modified_by=request.user,
                    version_number=version_number,
                    changes=changes
                )

                print("Budget Version Created:", created_version)

            return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, budget_id):
        if not check_dashboard_permission(request.user, 'delete_budget'):
            return Response({'error': 'Permission denied'}, status=403)    
        try:
            budget = Budget.objects.get(id=budget_id)
            budget.delete()
            return Response({"message": "Budget deleted successfully"}, status=status.HTTP_204_NO_CONTENT)
        except Budget.DoesNotExist:
            return Response({"error": "Budget not found"}, status=status.HTTP_404_NOT_FOUND)




class ApproveRejectBudgetView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, budget_id):
        if not check_dashboard_permission(request.user, 'approve_budget'):
            return Response({'error': 'Permission denied'}, status=403)

        try:
            budget = Budget.objects.get(id=budget_id)
        except Budget.DoesNotExist:
            return Response({"error": "Budget not found"}, status=status.HTTP_404_NOT_FOUND)

        new_status = request.data.get("status")
        if new_status not in ['approved', 'rejected']:
            return Response({"error": "Invalid status. Must be 'approved' or 'rejected'."}, status=status.HTTP_400_BAD_REQUEST)

        # ✅ Finance Reviewer Stage
        if request.user == budget.finance_reviewer and budget.status == 'pending_finance':
            version_number = 2  # Finance Review
            from_status = 'pending_finance'

            if new_status == 'approved':
                budget.status = 'pending_ceo'
                message = "Budget approved by Finance Reviewer, now pending CEO approval."
            else:
                budget.status = 'rejected'
                message = "Budget rejected by Finance Reviewer."

            budget.save()

        # ✅ CEO Stage
        elif request.user == budget.approver and budget.status == 'pending_ceo':
            version_number = 3  # CEO Final Approval
            from_status = 'pending_ceo'

            if new_status == 'approved':
                budget.status = 'approved'
                budget.approved_by = request.user
                message = "Budget approved by CEO, now finalized."
            else:
                budget.status = 'rejected'
                budget.approved_by = None
                message = "Budget rejected by CEO."

            budget.save()

        else:
            return Response({"error": "You are not authorized to approve this budget at this stage."}, status=status.HTTP_403_FORBIDDEN)

        # ✅ Save version history
        print("📘 Creating Budget Version Record")
        BudgetVersion.objects.create(
            budget_request=budget,
            modified_by=request.user,
            version_number=version_number,
            changes={
                'status': {
                    'from': from_status,
                    'to': budget.status
                }
            }
        )

        return Response({
            "message": message,
            "serial_number": budget.serial_number,
            "new_status": new_status,
            "approved_by": budget.approved_by.full_name if budget.approved_by else "N/A"
        }, status=status.HTTP_200_OK)



class BudgetExpenseView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request, budget_id):
        try:
            budget = Budget.objects.get(id=budget_id)
        except Budget.DoesNotExist:
            return Response({"error": "Budget not found"}, status=status.HTTP_404_NOT_FOUND)

        # ✅ RBAC: Only budget creator, finance reviewer, or approver can view expenses
        if not (
            request.user == budget.created_by or
            request.user == budget.finance_reviewer or
            request.user == budget.approver
        ):
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)

        expenses = budget.expenses.all().order_by('-spent_on')
        serializer = BudgetExpenseSerializer(expenses, many=True)
        return Response(serializer.data)

    def post(self, request, budget_id):
        if not check_dashboard_permission(request.user, 'log_budget_expense'):
            return Response({'error': 'Permission denied'}, status=403)

        try:
            budget = Budget.objects.get(id=budget_id, status='approved')
        except Budget.DoesNotExist:
            return Response({"error": "Approved budget not found"}, status=status.HTTP_404_NOT_FOUND)

        serializer = BudgetExpenseSerializer(data=request.data)
        if serializer.is_valid():
            expense_amount = Decimal(serializer.validated_data['amount'])

            if budget.utilized_budget + expense_amount > budget.assigned_budget:
                return Response({
                    "error": "This expense will exceed the assigned budget!",
                    "assigned_budget": budget.assigned_budget,
                    "utilized_budget": budget.utilized_budget,
                    "remaining_budget": budget.remaining_budget,
                    "attempted_expense": expense_amount,
                    "overage": (budget.utilized_budget + expense_amount) - budget.assigned_budget
                }, status=status.HTTP_400_BAD_REQUEST)

            if budget.created_by != request.user:
                return Response({"error": "Only the creator of this budget can log expenses."}, status=status.HTTP_403_FORBIDDEN)

            expense = serializer.save(budget=budget, created_by=request.user)
            budget.utilized_budget += expense.amount
            budget.save()

            return Response(BudgetExpenseSerializer(expense).data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



class BudgetIncrementRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, budget_id):
        if not check_dashboard_permission(request.user, 'request_budget_increment'):
            return Response({'error': 'Permission denied'}, status=403)
        try:
            budget = Budget.objects.get(id=budget_id, created_by=request.user)
        except Budget.DoesNotExist:
            return Response({"error": "Budget not found or you are not the owner"}, status=status.HTTP_404_NOT_FOUND)

        if budget.status != 'approved':
            return Response({"error": "Only approved budgets can request increments."}, status=status.HTTP_400_BAD_REQUEST)

        data = request.data.copy()
        data['budget'] = budget.id
        data['requested_by'] = request.user.id

        serializer = BudgetIncrementRequestSerializer(data=data)
        if serializer.is_valid():
            serializer.save(budget=budget, requested_by=request.user)
            receiver = budget.approved_by or budget.finance_reviewer
            if receiver:
                Message.objects.create(
                    sender=request.user,
                    receiver=receiver,
                    content=f"Increment request of {data['requested_amount']} for budget {budget.serial_number} has been submitted."
                    )
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ApproveRejectBudgetIncrementView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, increment_id):
        if not check_dashboard_permission(request.user, 'approve_budget_increment'):
            return Response({'error': 'Permission denied'}, status=403)

        try:
            increment = BudgetIncrementRequest.objects.get(id=increment_id)
            budget = increment.budget
        except BudgetIncrementRequest.DoesNotExist:
            return Response({"error": "Increment request not found"}, status=status.HTTP_404_NOT_FOUND)

        if request.user != budget.approver:
            return Response({"error": "Only the approver can review this increment request."}, status=status.HTTP_403_FORBIDDEN)

        new_status = request.data.get("status")
        if new_status not in ['approved', 'rejected']:
            return Response({"error": "Invalid status"}, status=status.HTTP_400_BAD_REQUEST)

        increment.status = new_status
        increment.reviewed_by = request.user
        increment.save()

        if new_status == 'approved':
            previous_amount = float(budget.assigned_budget)
            budget.assigned_budget += increment.requested_amount
            budget.save()

            print("📘 Creating Budget Version Record")
            BudgetVersion.objects.create(
                budget_request=budget,
                modified_by=request.user,
                version_number=3,  # Treat as final CEO modification
                changes={
                    'assigned_budget': {
                        'from': previous_amount,
                        'to': float(budget.assigned_budget)
                    },
                    'increment_reason': increment.reason,
                    'increment_amount': float(increment.requested_amount)
                }
            )

        return Response({
            "message": f"Budget increment request {new_status} successfully.",
            "serial_number": budget.serial_number,
            "new_budget_amount": budget.assigned_budget
        }, status=status.HTTP_200_OK)



class BudgetVersionHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, budget_id):
        budget = get_object_or_404(Budget, id=budget_id)

        # 🔹 Role-Based Access: Who Can View Budget History?
        if not (
            request.user == budget.created_by  
            or request.user == budget.finance_reviewer  
            or request.user == budget.approver  
        ):
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)

        # Fetch Budget Versions
        versions = BudgetVersion.objects.filter(budget_request=budget).order_by('-created_at')

        # Debugging: Print the versions count
        print("Number of Versions Found:", versions.count())

        serializer = BudgetVersionSerializer(versions, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)




#Sub-Categories Section

class IqamaRenewalItemView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, budget_id):
        if not check_dashboard_permission(request.user, 'submit_iqama_renewals'):
            return Response({'error': 'Permission denied'}, status=403)
        ...
        # (existing POST logic)

    def get(self, request, budget_id):
        if not check_dashboard_permission(request.user, 'view_iqama_renewals'):
            return Response({'error': 'Permission denied'}, status=403)
        ...
        # (existing GET logic)

    def patch(self, request, budget_id, item_id):
        if not check_dashboard_permission(request.user, 'modify_iqama_renewals'):
            return Response({'error': 'Permission denied'}, status=403)

        item = get_object_or_404(IqamaRenewalItem, id=item_id, budget_id=budget_id)
        serializer = IqamaRenewalItemSerializer(item, data=request.data, partial=True)

        if serializer.is_valid():
            serializer.save()


            budget = get_object_or_404(Budget, id=budget_id)
            budget.save()
            return Response(serializer.data, status=200)
        return Response(serializer.errors, status=400)





class MedicalInsuranceItemView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, budget_id):
        if not check_dashboard_permission(request.user, 'submit_medical_insurance'):
            return Response({'error': 'Permission denied'}, status=403)
        ...
        # (existing POST logic)

    def get(self, request, budget_id):
        if not check_dashboard_permission(request.user, 'view_medical_insurance'):
            return Response({'error': 'Permission denied'}, status=403)
        ...
        # (existing GET logic)

    def patch(self, request, budget_id, item_id):
        if not check_dashboard_permission(request.user, 'modify_medical_insurance'):
            return Response({'error': 'Permission denied'}, status=403)

        item = get_object_or_404(MedicalInsuranceItem, id=item_id, budget_id=budget_id)
        serializer = MedicalInsuranceItemSerializer(item, data=request.data, partial=True)

        if serializer.is_valid():
            serializer.save()
            budget = get_object_or_404(Budget, id=budget_id)
            budget.save()  # <- triggers recalculation after item update
            return Response(serializer.data, status=200)
        return Response(serializer.errors, status=400)






class BusinessTripItemView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, budget_id):
        if not check_dashboard_permission(request.user, 'submit_business_trip'):
            return Response({'error': 'Permission denied'}, status=403)

        budget = get_object_or_404(Budget, id=budget_id)
        serializer = BusinessTripItemSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save(budget=budget)
            budget.save()  # Trigger recalculation of assigned budget
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)

    def get(self, request, budget_id):
        if not check_dashboard_permission(request.user, 'view_business_trips'):
            return Response({'error': 'Permission denied'}, status=403)

        budget = get_object_or_404(Budget, id=budget_id)

        if request.user not in [budget.created_by, budget.finance_reviewer, budget.approver]:
            return Response({'error': 'Not authorized to view this budget'}, status=403)

        items = BusinessTripItem.objects.filter(budget=budget).order_by('id')
        serializer = BusinessTripItemSerializer(items, many=True)
        return Response(serializer.data, status=200)

    def patch(self, request, budget_id, item_id):
        if not check_dashboard_permission(request.user, 'modify_business_trip'):
            return Response({'error': 'Permission denied'}, status=403)

        item = get_object_or_404(BusinessTripItem, id=item_id, budget_id=budget_id)
        serializer = BusinessTripItemSerializer(item, data=request.data, partial=True)

        if serializer.is_valid():
            serializer.save()
            budget = get_object_or_404(Budget, id=budget_id)
            budget.save()
            return Response(serializer.data, status=200)
        return Response(serializer.errors, status=400)

