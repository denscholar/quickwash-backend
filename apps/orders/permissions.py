from rest_framework.permissions import BasePermission

from apps.accounts.models import CustomUser

Role = CustomUser.UserRole


ASSESSMENT_ROLES = (
    Role.LAUNDRY_STAFF,
    Role.LAUNDRY_MANAGER,
    Role.ADMIN,
    Role.SUPER_ADMIN,
)

MANAGEMENT_ROLES = (
    Role.LAUNDRY_MANAGER,
    Role.ADMIN,
    Role.SUPER_ADMIN,
)


class CanReceiveLaundry(BasePermission):

    message = "You cannot receive laundry."

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role in ASSESSMENT_ROLES
        )


class CanAssessLaundry(BasePermission):

    message = "You cannot assess laundry."

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role in ASSESSMENT_ROLES
        )


class IsLaundryManager(BasePermission):

    message = "Manager authorization is required."

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role in MANAGEMENT_ROLES
        )


class IsVerifiedCustomer(BasePermission):

    message = "A verified customer account is required."

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role == Role.CUSTOMER
            and user.is_phone_verified
        )
