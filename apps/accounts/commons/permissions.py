from rest_framework.permissions import BasePermission

from apps.accounts.models import CustomUser

Role = CustomUser.UserRole


class IsActiveUser(BasePermission):
    """
    Only active authenticated users.
    """

    message = "Your account is inactive or unauthorized."

    def has_permission(self, request, view):
        user = request.user

        return bool(user and user.is_authenticated and user.is_active)


class HasQuickWashRole(BasePermission):
    """
    Reusable role-based permission.

    Views define:
        allowed_roles = [...]
    """

    message = "You do not have permission to perform this action."

    def has_permission(self, request, view):
        user = request.user

        allowed_roles = getattr(view, "allowed_roles", [])

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role in allowed_roles
        )


class IsCustomer(BasePermission):

    message = "Only customers can access this resource."

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user.is_authenticated and user.is_active and user.role == Role.CUSTOMER
        )


class IsVerifiedCustomer(BasePermission):

    message = "Only customers with verified phone numbers " "can perform this action."

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user.is_authenticated
            and user.is_active
            and user.role == Role.CUSTOMER
            and user.is_phone_verified
        )


class IsRider(BasePermission):

    message = "Only riders can access this resource."

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user.is_authenticated and user.is_active and user.role == Role.RIDER
        )


class IsLaundryStaff(BasePermission):

    message = "Only laundry staff can access this resource."

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user.is_authenticated and user.is_active and user.role == Role.LAUNDRY_STAFF
        )


class IsLaundryManager(BasePermission):

    message = "Only laundry managers can access this resource."

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user.is_authenticated
            and user.is_active
            and user.role == Role.LAUNDRY_MANAGER
        )


class IsQuickWashAdmin(BasePermission):

    message = "Administrator access required."

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user.is_authenticated
            and user.is_active
            and user.role
            in [
                Role.ADMIN,
                Role.SUPER_ADMIN,
            ]
        )


class IsQuickWashSuperAdmin(BasePermission):

    message = "Super administrator access required."

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user.is_authenticated and user.is_active and user.role == Role.SUPER_ADMIN
        )


class CanAssessLaundry(BasePermission):

    message = "You cannot assess laundry."

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user.is_authenticated and user.is_active and user.can_assess_laundry
        )


class CanManageLaundry(BasePermission):

    message = "You cannot manage laundry operations."

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user.is_authenticated and user.is_active and user.can_manage_laundry
        )


class CanApprovePaymentException(BasePermission):

    message = "You cannot approve payment exceptions."

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user.is_authenticated
            and user.is_active
            and user.can_approve_payment_exception
        )


class CanManageStaff(BasePermission):

    message = "You cannot manage staff accounts."

    def has_permission(self, request, view):
        user = request.user

        return bool(user.is_authenticated and user.is_active and user.can_manage_staff)


class CanManageAdmins(BasePermission):

    message = "You cannot manage administrator accounts."

    def has_permission(self, request, view):
        user = request.user

        return bool(user.is_authenticated and user.is_active and user.can_manage_admins)


class IsOrderOwner(BasePermission):
    """
    Object-level permission for customer-owned orders.

    Assumes the order has a customer FK.
    """

    message = "You cannot access this order."

    def has_object_permission(self, request, view, obj):
        user = request.user

        return bool(
            user.is_authenticated
            and user.is_active
            and user.role == Role.CUSTOMER
            and obj.customer_id == user.pk
        )


class IsAssignedRider(BasePermission):
    """
    Object-level permission for assigned riders.

    Assumes the object has a rider FK.
    """

    message = "This delivery is not assigned to you."

    def has_object_permission(self, request, view, obj):
        user = request.user

        return bool(
            user.is_authenticated
            and user.is_active
            and user.role == Role.RIDER
            and obj.rider_id == user.pk
        )
