import uuid

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone

# =================================================
# LAUNDRY ORDER
# ================================================


class LaundryOrder(models.Model):
    """
    This model stores received laundry
    """

    class OrderType(models.TextChoices):
        ONLINE = "online", "Online"
        WALK_IN = "walk_in", "Walk-in"

    class Status(models.TextChoices):
        RECEIVED = "received", "Received"
        ASSESSING = "assessing", "Assessing"
        AWAITING_APPROVAL = ("awaiting_approval", "Awaiting Price Approval")
        DISPUTED = "disputed", "Disputed"
        AWAITING_PAYMENT = ("awaiting_payment", "Awaiting Payment")
        PAID = "paid", "Paid"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    order_reference = models.CharField(max_length=30, unique=True, editable=False)

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="laundry_orders",
    )

    booking = models.OneToOneField(
        "bookings.PickupBooking",
        on_delete=models.PROTECT,
        related_name="laundry_order",
        null=True,
        blank=True,
    )

    order_type = models.CharField(max_length=20, choices=OrderType.choices)

    turnaround = models.CharField(
        max_length=20,
        choices=[
            ("standard", "Standard"),
            ("same_day", "Same-Day"),
        ],
    )

    status = models.CharField(
        max_length=30, choices=Status.choices, default=Status.RECEIVED, db_index=True
    )

    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="received_laundry_orders",
    )

    received_at = models.DateTimeField(default=timezone.now)

    intake_bag_count = models.PositiveIntegerField(
        default=1, validators=[MinValueValidator(1)]
    )

    intake_notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "laundry_orders"
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.order_reference:
            self.order_reference = f"QWO-{uuid.uuid4().hex[:12].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.order_reference


# =================================================
# LAUNDRY ASSESSMENT
# ================================================


class LaundryAssessment(models.Model):
    """
    This model stores the assessment version and its approval state
    """

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted"
        APPROVED = "approved", "Approved"
        DISPUTED = "disputed", "Disputed"
        SUPERSEDED = "superseded", "Superseded"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    order = models.ForeignKey(
        LaundryOrder, on_delete=models.PROTECT, related_name="assessments"
    )

    version = models.PositiveIntegerField(default=1)

    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT
    )

    assessed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="laundry_assessments",
    )

    subtotal = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00")
    )

    additional_charges = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(0)],
    )

    total_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00")
    )

    assessment_notes = models.TextField(blank=True)

    submitted_at = models.DateTimeField(null=True, blank=True)

    approved_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "laundry_assessments"

        ordering = ["-version"]

        constraints = [
            models.UniqueConstraint(
                fields=["order", "version"], name="unique_order_assessment_version"
            ),
            models.CheckConstraint(
                condition=models.Q(additional_charges__gte=0),
                name="assessment_charges_nonnegative",
            ),
        ]

    def __str__(self):
        return f"{self.order.order_reference} " f"- Assessment v{self.version}"


# =================================================
# LAUNDRY ASSESSMENT ITEM
# ================================================

class LaundryAssessmentItem(models.Model):
    """
    Stores verified clothing quantities, treatments, and prices
    """

    class Condition(models.TextChoices):
        GOOD = "good", "Good"
        STAINED = "stained", "Stained"
        DAMAGED = "damaged", "Damaged"
        DELICATE = "delicate", "Delicate"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    assessment = models.ForeignKey(
        LaundryAssessment, on_delete=models.CASCADE, related_name="items"
    )

    laundry_item = models.ForeignKey(
        "laundry_services.LaundryItem", on_delete=models.PROTECT
    )

    service = models.ForeignKey(
        "laundry_services.LaundryService", on_delete=models.PROTECT
    )

    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    condition = models.CharField(
        max_length=20, choices=Condition.choices, default=Condition.GOOD
    )

    condition_notes = models.TextField(blank=True)

    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    line_total = models.DecimalField(max_digits=12, decimal_places=2)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "laundry_assessment_items"

        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1),
                name="assessment_item_quantity_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(unit_price__gte=0),
                name="assessment_item_price_nonnegative",
            ),
        ]

    def __str__(self):
        return f"{self.laundry_item.name} x {self.quantity}"


# =================================================
# LAUNDRY PRICE DISPUTS
# ================================================

class LaundryPriceDispute(models.Model):

    """
    Records customer price disputes and manager decisions
    """

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        RESOLVED = "resolved", "Resolved"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    assessment = models.OneToOneField(
        LaundryAssessment, on_delete=models.PROTECT, related_name="dispute"
    )

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="price_disputes",
    )

    reason = models.TextField()

    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.OPEN
    )

    resolution_notes = models.TextField(blank=True)

    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="resolved_price_disputes",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "laundry_price_disputes"

    def __str__(self):
        return f"Dispute: {self.assessment.order.order_reference}"
