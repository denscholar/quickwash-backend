from rest_framework.permissions import BasePermission

from apps.accounts.models import CustomUser

Role = CustomUser.UserRole


MANAGEMENT_ROLES = (
    Role.LAUNDRY_MANAGER,
    Role.ADMIN,
    Role.SUPER_ADMIN,
)


class IsLogisticsManager(BasePermission):

    message = "Only authorized managers can manage pickup assignments."

    def has_permission(self, request, view):

        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role in MANAGEMENT_ROLES
        )


class IsApprovedRider(BasePermission):

    message = "An approved rider account is required."

    def has_permission(self, request, view):

        user = request.user

        if not (
            user
            and user.is_authenticated
            and user.is_active
            and user.role == Role.RIDER
        ):
            return False

        return hasattr(user, "rider_profile") and user.rider_profile.is_approved


class CanAccessPickupAssignments(BasePermission):

    message = "You cannot access pickup assignments."

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        if not user.is_active:
            return False

        if user.role in MANAGEMENT_ROLES:
            return True

        return (
            user.role == Role.RIDER
            and hasattr(user, "rider_profile")
            and user.rider_profile.is_approved
        )
