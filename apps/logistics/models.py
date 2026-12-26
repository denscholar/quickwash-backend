from django.db import models
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

# ===================================================
# RIDER PROFILE
# ===================================================


class RiderProfile(models.Model):

    class Availability(models.TextChoices):
        AVAILABLE = "available", "Available"
        BUSY = "busy", "Busy"
        OFFLINE = "offline", "Offline"

    class VehicleType(models.TextChoices):
        MOTORCYCLE = "motorcycle", "Motorcycle"
        BICYCLE = "bicycle", "Bicycle"
        CAR = "car", "Car"
        VAN = "van", "Van"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="rider_profile"
    )

    vehicle_type = models.CharField(
        max_length=20, choices=VehicleType.choices, default=VehicleType.MOTORCYCLE
    )

    vehicle_registration_number = models.CharField(max_length=30, blank=True)

    availability = models.CharField(
        max_length=20,
        choices=Availability.choices,
        default=Availability.OFFLINE,
        db_index=True,
    )

    is_approved = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "logistics_rider_profiles"

    def __str__(self):
        return self.user.phone_number


# =============================================
# PICKUP ASSIGNMENT
# ==============================================


class PickupAssignment(models.Model):

    class AssignmentStatus(models.TextChoices):
        ASSIGNED = "assigned", "Assigned"
        PICKED_UP = "picked_up", "Picked Up"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    booking = models.OneToOneField(
        "bookings.PickupBooking",
        on_delete=models.PROTECT,
        related_name="pickup_assignment",
    )

    rider = models.ForeignKey(
        RiderProfile, on_delete=models.PROTECT, related_name="pickup_assignments"
    )

    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="assigned_pickups",
    )

    status = models.CharField(
        max_length=20,
        choices=AssignmentStatus.choices,
        default=AssignmentStatus.ASSIGNED,
        db_index=True,
    )

    assigned_at = models.DateTimeField(default=timezone.now)

    picked_up_at = models.DateTimeField(null=True, blank=True)

    pickup_notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "logistics_pickup_assignments"

        indexes = [
            models.Index(fields=["rider", "status"], name="pickup_rider_status_idx"),
        ]

    def __str__(self):
        return f"{self.booking.booking_reference} - " f"{self.rider.user.phone_number}"


# ==========================================================
# PICKUP ASSIGNMENT HISTORY
# ==========================================================


class PickupAssignmentHistory(models.Model):

    class EventType(models.TextChoices):
        ASSIGNED = "assigned", "Assigned"
        REASSIGNED = "reassigned", "Reassigned"
        PICKED_UP = "picked_up", "Picked Up"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    assignment = models.ForeignKey(
        PickupAssignment, on_delete=models.PROTECT, related_name="history"
    )

    event_type = models.CharField(max_length=20, choices=EventType.choices)

    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="pickup_events"
    )

    previous_rider = models.ForeignKey(
        RiderProfile, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )

    new_rider = models.ForeignKey(
        RiderProfile, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "logistics_pickup_history"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.assignment.booking.booking_reference} " f"- {self.event_type}"
