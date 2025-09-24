# Enterprise HR Management System

A comprehensive Human Resources management platform built with Django REST Framework, featuring role-based access control, budget management workflows, employee lifecycle management, and automated approval processes.

## Features

### Employee Management
- **Employee Registration & Authentication** - JWT-based authentication with refresh tokens
- **Profile Management** - Complete employee profiles with departments, roles, and access levels
- **Role-Based Access Control (RBAC)** - Granular permissions system with custom dashboard roles
- **Employee Directory** - Searchable employee listing with department filtering

### Budget Management System
- **Multi-Stage Approval Workflow** - Finance review → CEO approval process
- **Budget Categories & Subcategories** - Organized budget structure with specialized items
- **Expense Tracking** - Real-time budget utilization with overage protection
- **Budget Increment Requests** - Formal process for budget increases
- **Audit Trail** - Complete version history of all budget modifications
- **Unique Serial Numbers** - Auto-generated tracking identifiers

### Leave Management
- **Leave Request Submission** - Multiple leave types with document attachments
- **Approval Workflow** - Assigned reviewers with notification system
- **Leave Balance Tracking** - Automatic deduction from annual leave quotas
- **Leave Reports** - CSV export functionality for HR analytics
- **Calendar Integration** - Date-based leave scheduling

### Task Management
- **Task Assignment** - Manager-to-employee task delegation
- **Progress Tracking** - Task completion notifications
- **Task History** - Complete audit trail of assignments and completions

### Internal Communication
- **Messaging System** - Employee-to-employee messaging
- **Announcements** - Company-wide notifications from management
- **Notification System** - Real-time updates for approvals and assignments
- **Read Receipts** - Message status tracking

## Technical Architecture

### Backend Technology Stack
- **Framework**: Django 4.x with Django REST Framework
- **Database**: PostgreSQL with optimized queries
- **Authentication**: JWT with SimpleJWT library
- **File Handling**: Multi-part parser for document uploads
- **Permissions**: Custom RBAC implementation
- **API Design**: RESTful endpoints with comprehensive error handling

### Key Components

#### Custom Permission System
```python
class DashboardRolePermission(BasePermission):
    def __init__(self, allowed_roles):
        self.allowed_roles = allowed_roles
    
    def has_permission(self, request, view):
        return check_dashboard_permission(request.user, required_permission)
```

#### Budget Workflow Engine
- **Status Tracking**: pending_finance → pending_ceo → approved/rejected
- **Version Control**: Automatic versioning on all modifications
- **Serial Number Generation**: Unique identifiers with business logic
- **Expense Validation**: Budget overage protection

#### Advanced Query Filtering
- **Dynamic Permissions**: Q() object filtering based on user roles
- **Multi-table Relationships**: Optimized JOIN operations
- **Audit Logging**: Comprehensive change tracking

## API Endpoints

### Authentication
- `POST /api/auth/register/` - Employee registration
- `POST /api/auth/login/` - User authentication
- `POST /api/auth/refresh/` - Token refresh

### Employee Management
- `GET /api/employees/` - List all employees (role-based)
- `GET /api/employees/profile/` - Current user profile
- `PUT /api/employees/{username}/` - Update employee details
- `DELETE /api/employees/{id}/` - Remove employee (CEO only)

### Budget Management
- `GET /api/budgets/` - List budgets
- `POST /api/budgets/` - Submit new budget
- `PATCH /api/budgets/{id}/` - Modify budget (role-based)
- `PUT /api/budgets/{id}/approve/` - Approve/reject budget
- `GET /api/budgets/{id}/versions/` - View version history
- `POST /api/budgets/{id}/expenses/` - Log expense
- `POST /api/budgets/{id}/increment/` - Request increment

### Leave Management
- `GET /api/leave-requests/` - View leave requests
- `POST /api/leave-requests/` - Submit leave request
- `PUT /api/leave-requests/{id}/approve/` - Approve/reject leave
- `DELETE /api/leave-requests/{id}/` - Delete pending request
- `GET /api/leave-requests/report/{employee_id}/` - Generate CSV report

### Task Management
- `GET /api/tasks/` - View assigned/created tasks
- `POST /api/tasks/` - Create new task
- `PATCH /api/tasks/{id}/` - Mark task complete
- `DELETE /api/tasks/{id}/` - Delete task
- `POST /api/tasks/{id}/notify/` - Notify completion

### Communication
- `GET /api/messages/` - View inbox/sent messages
- `POST /api/messages/` - Send message
- `POST /api/messages/{id}/read/` - Mark as read
- `DELETE /api/messages/{id}/` - Delete message
- `GET /api/announcements/` - View announcements
- `POST /api/announcements/` - Create announcement (Manager only)

## Installation & Setup

### Prerequisites
- Python 3.9+
- PostgreSQL 13+
- Redis (for caching/sessions)

### Environment Variables
```env
DEBUG=False
SECRET_KEY=your-secret-key
DATABASE_URL=postgresql://user:pass@localhost/hrdb
REDIS_URL=redis://localhost:6379
JWT_SECRET_KEY=your-jwt-secret
EMAIL_HOST=smtp.company.com
EMAIL_PORT=587
EMAIL_HOST_USER=noreply@company.com
EMAIL_HOST_PASSWORD=email-password
```

### Installation Steps
```bash
# Clone repository
git clone https://github.com/ayedalqarni/hr-management-system.git
cd hr-management-system

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt

# Database setup
python manage.py makemigrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Load initial data (optional)
python manage.py loaddata fixtures/initial_roles.json

# Run development server
python manage.py runserver
```

### Production Deployment
```bash
# Collect static files
python manage.py collectstatic --noinput

# Run with Gunicorn
gunicorn hrmanagement.wsgi:application --bind 0.0.0.0:8000

# Or use Docker
docker build -t hr-management .
docker run -p 8000:8000 hr-management
```

## Security Features

- **JWT Authentication** with refresh token rotation
- **Role-Based Access Control** with granular permissions
- **Input Validation** on all endpoints
- **File Upload Security** with type validation
- **CORS Configuration** for frontend integration
- **Audit Logging** for compliance tracking
- **Permission Decorators** on sensitive operations

## Database Schema

### Core Models
- **Employee** - Extended user model with HR fields
- **DashboardRole** - Role definitions with permissions
- **Budget** - Budget requests with approval workflow
- **BudgetVersion** - Version control for modifications
- **BudgetExpense** - Expense tracking against budgets
- **LeaveRequest** - Leave applications with approvals
- **ToDoTask** - Task assignments and tracking
- **Message** - Internal communication system
- **Announcement** - Company-wide notifications

### Specialized Budget Items
- **IqamaRenewalItem** - Visa renewal tracking
- **MedicalInsuranceItem** - Insurance management
- **BusinessTripItem** - Travel expense planning

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/new-feature`)
3. Commit changes (`git commit -am 'Add new feature'`)
4. Push to branch (`git push origin feature/new-feature`)
5. Create Pull Request

## Testing

```bash
# Run test suite
python manage.py test

# Run with coverage
coverage run --source='.' manage.py test
coverage report
```

## License

This project is proprietary software developed for internal use.

## Support

For technical support or feature requests, contact the development team or create an issue in the repository.