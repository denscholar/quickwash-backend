import uuid
from django.conf import settings
from django.utils import timezone
from django.db import models
from django.contrib.auth.models import (
    AbstractBaseUser,
    PermissionsMixin,
)

from .managers import MyUserManager


class CustomUser(AbstractBaseUser, PermissionsMixin):
    """
    Main authentication model for QuickWash.

    Supports:
    - Customers
    - Riders
    - Laundry Staff
    - Laundry Managers
    - Administrators
    - Super Administrators
    """

    class UserRole(models.TextChoices):

        CUSTOMER = "customer", "Customer"

        RIDER = "rider", "Rider"

        LAUNDRY_STAFF = ("laundry_staff", "Laundry Staff")

        LAUNDRY_MANAGER = ("laundry_manager", "Laundry Manager")

        ADMIN = "admin", "Admin"

        SUPER_ADMIN = ("super_admin", "Super Admin")

    # -----------------------------------
    # PRIMARY KEY
    # -----------------------------------

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # -----------------------------------
    # PERSONAL INFORMATION
    # -----------------------------------

    first_name = models.CharField(max_length=150)

    last_name = models.CharField(max_length=150)

    email = models.EmailField(max_length=254, unique=True, null=True, blank=True)

    phone_number = models.CharField(max_length=20, unique=True, db_index=True)

    # -----------------------------------
    # USER ROLE
    # -----------------------------------

    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.CUSTOMER,
        db_index=True,
    )

    # -----------------------------------
    # ACCOUNT VERIFICATION
    # -----------------------------------

    is_phone_verified = models.BooleanField(default=False)

    is_email_verified = models.BooleanField(default=False)

    # -----------------------------------
    # ACCOUNT STATUS
    # -----------------------------------

    is_active = models.BooleanField(default=True)

    is_staff = models.BooleanField(default=False)

    # -----------------------------------
    # TIMESTAMPS
    # -----------------------------------

    date_joined = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    # -----------------------------------
    # CUSTOM MANAGER
    # -----------------------------------

    objects = MyUserManager()

    # -----------------------------------
    # AUTHENTICATION CONFIGURATION
    # -----------------------------------

    USERNAME_FIELD = "phone_number"

    REQUIRED_FIELDS = []

    # -----------------------------------
    # MODEL CONFIGURATION
    # -----------------------------------

    class Meta:
        db_table = "accounts_users"

        verbose_name = "User"

        verbose_name_plural = "Users"

        ordering = ["-date_joined"]

        indexes = [
            models.Index(fields=["role", "is_active"], name="user_role_active_idx"),
        ]

    # -----------------------------------
    # STRING REPRESENTATION
    # -----------------------------------

    def __str__(self):
        return self.phone_number

    # -----------------------------------
    # USER PROPERTIES
    # -----------------------------------

    @property
    def full_name(self):
        return (f"{self.first_name} {self.last_name}").strip()

    def get_full_name(self):
        return self.full_name

    def get_short_name(self):
        return self.first_name

    # -----------------------------------
    # ROLE CHECKS
    # -----------------------------------

    @property
    def is_customer(self):
        return self.role == self.UserRole.CUSTOMER

    @property
    def is_rider(self):
        return self.role == self.UserRole.RIDER

    @property
    def is_laundry_staff(self):
        return self.role == self.UserRole.LAUNDRY_STAFF

    @property
    def is_laundry_manager(self):
        return self.role == self.UserRole.LAUNDRY_MANAGER

    @property
    def is_quickwash_admin(self):
        return self.role == self.UserRole.ADMIN

    @property
    def is_quickwash_super_admin(self):
        return self.role == self.UserRole.SUPER_ADMIN

    # -----------------------------------
    # OPERATIONAL PERMISSIONS
    # -----------------------------------

    @property
    def can_assess_laundry(self):
        return self.is_active and self.role in [
            self.UserRole.LAUNDRY_STAFF,
            self.UserRole.LAUNDRY_MANAGER,
            self.UserRole.ADMIN,
            self.UserRole.SUPER_ADMIN,
        ]

    @property
    def can_manage_laundry(self):
        return self.is_active and self.role in [
            self.UserRole.LAUNDRY_MANAGER,
            self.UserRole.ADMIN,
            self.UserRole.SUPER_ADMIN,
        ]

    @property
    def can_approve_payment_exception(self):
        return self.is_active and self.role in [
            self.UserRole.LAUNDRY_MANAGER,
            self.UserRole.ADMIN,
            self.UserRole.SUPER_ADMIN,
        ]

    @property
    def can_manage_staff(self):
        return self.is_active and self.role in [
            self.UserRole.ADMIN,
            self.UserRole.SUPER_ADMIN,
        ]

    @property
    def can_manage_admins(self):
        return self.is_active and self.is_quickwash_super_admin


# ==================================================
# OTP Model
# ==================================================

class PhoneOTP(models.Model):

    class Purpose(models.TextChoices):
        PHONE_VERIFICATION = ("phone_verification", "Phone Verification")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="phone_otps"
    )

    purpose = models.CharField(
        max_length=30, choices=Purpose.choices, default=Purpose.PHONE_VERIFICATION
    )

    otp_hash = models.CharField(max_length=255)

    expires_at = models.DateTimeField()

    attempts = models.PositiveSmallIntegerField(default=0)

    is_used = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "accounts_phone_otps"
        ordering = ["-created_at"]

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at

    def __str__(self):
        return f"{self.user.phone_number} - {self.purpose}"




# =========================================================
# SMS OUTBOX MODEL
# =========================================================


class SMSOutbox(models.Model):

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        ACCEPTED = "accepted", "Accepted by Provider"
        FAILED = "failed", "Failed"
        UNKNOWN = "unknown", "Unknown Outcome"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sms_outbox"
    )

    otp = models.ForeignKey(
        "accounts.PhoneOTP", on_delete=models.CASCADE, related_name="sms_messages"
    )

    phone_number = models.CharField(max_length=20)

    # Encrypted OTP message, never plaintext.
    encrypted_message = models.TextField()

    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True
    )

    attempts = models.PositiveSmallIntegerField(default=0)

    provider = models.CharField(max_length=30, default="termii")

    provider_message_id = models.CharField(max_length=150, null=True, blank=True)

    last_error = models.TextField(null=True, blank=True)

    next_attempt_at = models.DateTimeField(null=True, blank=True)

    processing_started_at = models.DateTimeField(null=True, blank=True)

    accepted_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "accounts_sms_outbox"
        ordering = ["created_at"]

        indexes = [
            models.Index(
                fields=["status", "next_attempt_at"], name="sms_status_retry_idx"
            ),
        ]
