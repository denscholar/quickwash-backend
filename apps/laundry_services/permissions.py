from rest_framework.permissions import BasePermission, SAFE_METHODS

from apps.accounts.models import CustomUser


class CanManageLaundryCatalogue(BasePermission):
    """
    This ensures: Customers can retrieve available services.
    Riders can retrieve available services.
    Laundry staff can view the catalogue.
    Managers and administrators can manage services and pricing.
    """

    message = "You do not have permission " "to manage laundry services."

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        if not user.is_active:
            return False

        if request.method in SAFE_METHODS:
            return True

        return user.role in [
            CustomUser.UserRole.LAUNDRY_MANAGER,
            CustomUser.UserRole.ADMIN,
            CustomUser.UserRole.SUPER_ADMIN,
        ]
