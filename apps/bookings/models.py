from django.db import models
import uuid

from django.conf import settings
from django.db import models

from apps.customers.models import CustomerAddress
from apps.laundry_services.models import ServicePrice


# ===============================================
# ServiceArea MODEL
# ================================================


class ServiceArea(models.Model):

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    name = models.CharField(max_length=100)

    city = models.CharField(max_length=100, default="Abuja")

    state = models.CharField(max_length=100, default="FCT")

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "quickwash_service_areas"

        constraints = [
            models.UniqueConstraint(
                fields=["name", "city", "state"], name="unique_quickwash_service_area"
            )
        ]

        ordering = ["name"]

    def __str__(self):
        return f"{self.name}, {self.city}"


class PickupBooking(models.Model):

    class BookingType(models.TextChoices):
        ONLINE = "online", "Online Pickup"
        WALK_IN = "walk_in", "Walk-in"

    class BookingStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        RIDER_ASSIGNED = "rider_assigned", "Rider Assigned"
        PICKED_UP = "picked_up", "Picked Up"
        CANCELLED = "cancelled", "Cancelled"

    class PickupTimeSlot(models.TextChoices):
        MORNING = "morning", "8AM - 12PM"
        AFTERNOON = "afternoon", "12PM - 4PM"
        EVENING = "evening", "4PM - 7PM"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    booking_reference = models.CharField(max_length=30, unique=True, editable=False)

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pickup_bookings",
    )

    booking_type = models.CharField(
        max_length=20, choices=BookingType.choices, default=BookingType.ONLINE
    )

    pickup_address = models.ForeignKey(
        CustomerAddress, on_delete=models.PROTECT, related_name="pickup_bookings"
    )
    service_area = models.ForeignKey(
        ServiceArea,
        on_delete=models.PROTECT,
        related_name="pickup_bookings",
        null=True,
        blank=True,
    )

    pickup_address_snapshot = models.JSONField(default=dict)

    turnaround = models.CharField(
        max_length=20, choices=ServicePrice.Turnaround.choices
    )

    pickup_date = models.DateField()

    pickup_time_slot = models.CharField(max_length=20, choices=PickupTimeSlot.choices)

    pickup_instructions = models.TextField(blank=True)

    status = models.CharField(
        max_length=30,
        choices=BookingStatus.choices,
        default=BookingStatus.PENDING,
        db_index=True,
    )

    cancelled_at = models.DateTimeField(null=True, blank=True)

    cancellation_reason = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "pickup_bookings"

        ordering = ["-created_at"]

        indexes = [
            models.Index(
                fields=["customer", "status"], name="booking_customer_status_idx"
            ),
            models.Index(
                fields=["pickup_date", "status"], name="booking_date_status_idx"
            ),
        ]

    def save(self, *args, **kwargs):

        if not self.booking_reference:

            self.booking_reference = f"QW-{uuid.uuid4().hex[:12].upper()}"

        super().save(*args, **kwargs)

    def __str__(self):
        return self.booking_reference


# ================================================
# PICKUP SLOT
# ================================================


class PickupSlotCapacity(models.Model):

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    pickup_date = models.DateField()

    pickup_time_slot = models.CharField(
        max_length=20, choices=PickupBooking.PickupTimeSlot.choices
    )

    max_bookings = models.PositiveIntegerField(default=10)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "quickwash_pickup_slot_capacity"

        constraints = [
            models.UniqueConstraint(
                fields=["pickup_date", "pickup_time_slot"],
                name="unique_pickup_date_slot",
            ),
            models.CheckConstraint(
                condition=models.Q(max_bookings__gte=1), name="pickup_capacity_positive"
            ),
        ]

    def __str__(self):
        return (
            f"{self.pickup_date} - "
            f"{self.pickup_time_slot}: "
            f"{self.max_bookings} bookings"
        )
