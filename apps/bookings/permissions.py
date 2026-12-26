from rest_framework.permissions import BasePermission

from apps.accounts.models import CustomUser


class CanAccessPickupBookings(BasePermission):

    message = "You do not have permission " "to access pickup bookings."

    ALLOWED_ROLES = [
        CustomUser.UserRole.CUSTOMER,
        CustomUser.UserRole.LAUNDRY_MANAGER,
        CustomUser.UserRole.ADMIN,
        CustomUser.UserRole.SUPER_ADMIN,
    ]

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        if not user.is_active:
            return False

        if user.role not in self.ALLOWED_ROLES:
            return False

        if user.role == CustomUser.UserRole.CUSTOMER:
            return user.is_phone_verified

        return True


class IsBookingOwner(BasePermission):

    message = "You cannot modify this booking."

    def has_object_permission(self, request, view, obj):

        return request.user.is_authenticated and obj.customer_id == request.user.pk
