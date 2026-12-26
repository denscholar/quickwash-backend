from rest_framework.permissions import BasePermission

from apps.accounts.models import CustomUser


class IsVerifiedCustomer(BasePermission):

    message = "Only customers with verified phone numbers " "can manage addresses."

    def has_permission(self, request, view):

        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role == CustomUser.UserRole.CUSTOMER
            and user.is_phone_verified
        )


class IsAddressOwner(BasePermission):

    message = "You cannot access this address."

    def has_object_permission(self, request, view, obj):

        return request.user.is_authenticated and obj.customer_id == request.user.pk
