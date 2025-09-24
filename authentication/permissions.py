from rest_framework.permissions import BasePermission
from .models import DashboardRole


class DashboardRolePermission(BasePermission):
    allowed_roles = []

    def __init__(self, allowed_roles=None):
        if allowed_roles is not None:
            self.allowed_roles = allowed_roles

    def has_permission(self, request, view):
        user = request.user
        if not hasattr(user, 'dashboard_role') or not user.dashboard_role:
            return False
        return user.dashboard_role.name in self.allowed_roles



def check_dashboard_permission(user, permission_code):
    """Check if the logged-in user has a specific dashboard permission."""
    if user.is_superuser:
        return True  # Superuser bypasses all checks

    if hasattr(user, 'dashboard_role') and user.dashboard_role:
        return user.dashboard_role.permissions.filter(code=permission_code).exists()
    return False