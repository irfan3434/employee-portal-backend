from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from .views import RegisterEmployeeView, LoginView
from .views import EmployeeDataView
from .views import ListEmployeesView
from .views import RemoveEmployeeView
from .views import UpdateEmployeeView
from .views import AnnouncementsView
from .views import ToDoListView 
from .views import ToDoTaskDetailView
from .views import NotifyTaskCompletionView
from .views import SendMessageView
from .views import MessageListView
from .views import MarkMessageAsReadView
from .views import DeleteMessageView
from .views import LeaveRequestView
from .views import ApproveRejectLeaveView
from .views import GenerateLeaveReport
from .views import DeleteLeaveRequestView
from .views import ListStaffUsersView
from .views import StaffLeaveRequestsView
from .views import BudgetView
from .views import ApproveRejectBudgetView
from .views import BudgetExpenseView
from .views import BudgetIncrementRequestView
from .views import ApproveRejectBudgetIncrementView
from .views import BudgetVersionHistoryView
from .views import IqamaRenewalItemView
from .views import MedicalInsuranceItemView  
from .views import BusinessTripItemView


urlpatterns = [
    path('register/', RegisterEmployeeView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('employee-data/', EmployeeDataView.as_view(), name='employee-data'),
    path('list-users/', ListEmployeesView.as_view(), name='list-users'),
    path('remove-user/<str:employee_id>/', RemoveEmployeeView.as_view(), name='remove-user'),
    path('update-user/<str:username>/', UpdateEmployeeView.as_view(), name='update-user'),
    path('announcements/', AnnouncementsView.as_view(), name='announcements'),
    path('announcements/<int:announcement_id>/', AnnouncementsView.as_view(), name='announcements-delete'),
    path('todo/', ToDoListView.as_view(), name='todo-list'),
    path('todo/<int:task_id>/', ToDoTaskDetailView.as_view(), name='todo-detail'),
    path('todo/<int:task_id>/notify/', NotifyTaskCompletionView.as_view(), name='todo-notify'),
    path('messages/send/', SendMessageView.as_view(), name='send-message'),
    path('messages/', MessageListView.as_view(), name='list-messages'),
    path('messages/read/<int:message_id>/', MarkMessageAsReadView.as_view(), name='mark-message-read'),
    path('messages/delete/<int:message_id>/', DeleteMessageView.as_view(), name='delete-message'),
    path('leave-requests/', LeaveRequestView.as_view(), name='leave-requests'),
    path('leave-requests/<int:leave_id>/', ApproveRejectLeaveView.as_view(), name='approve-reject-leave'),
    path('leave-report/<str:employee_id>/', GenerateLeaveReport.as_view(), name='leave-report'),
    path('leave-requests/<int:leave_id>/delete/', DeleteLeaveRequestView.as_view(), name='delete-leave-request'),
    path('list-staff/', ListStaffUsersView.as_view(), name='list-staff'),
    path('staff-leave-requests/', StaffLeaveRequestsView.as_view(), name='staff-leave-requests'),  
    path('budgets/', BudgetView.as_view(), name='list-create-budgets'),  
    path('budgets/<int:budget_id>/', BudgetView.as_view(), name='update-delete-budget'),  
    path('budgets/<int:budget_id>/approve-reject/', ApproveRejectBudgetView.as_view(), name='approve-reject-budget'),
    path('budgets/<int:budget_id>/expenses/', BudgetExpenseView.as_view(), name='budget-expenses'),
    path('budgets/<int:budget_id>/request-increment/', BudgetIncrementRequestView.as_view(), name='request-increment'),
    path('budgets/increment/<int:increment_id>/review/', ApproveRejectBudgetIncrementView.as_view(), name='review-increment'),
    path('budgets/<int:budget_id>/versions/', BudgetVersionHistoryView.as_view(), name='budget-version-history'),
    path('budgets/<int:budget_id>/iqama-renewals/<int:item_id>/', IqamaRenewalItemView.as_view()),
    path('budgets/<int:budget_id>/medical-insurance/<int:item_id>/', MedicalInsuranceItemView.as_view()),
    path('budgets/<int:budget_id>/business-trips/<int:item_id>/', BusinessTripItemView.as_view()),
] 
 
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)