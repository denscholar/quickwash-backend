import uuid

from django.db import models
from django.core.validators import MinValueValidator


class LaundryCategory(models.Model):

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    name = models.CharField(max_length=100, unique=True)

    description = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "laundry_categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class LaundryItem(models.Model):

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    category = models.ForeignKey(
        LaundryCategory, on_delete=models.PROTECT, related_name="items"
    )

    name = models.CharField(max_length=100)

    description = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "laundry_items"
        ordering = ["name"]

        constraints = [
            models.UniqueConstraint(
                fields=["category", "name"], name="unique_item_per_category"
            )
        ]

    def __str__(self):
        return f"{self.category.name} - {self.name}"


class LaundryService(models.Model):

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    name = models.CharField(max_length=100, unique=True)

    description = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "laundry_services"
        ordering = ["name"]

    def __str__(self):
        return self.name


class ServicePrice(models.Model):

    class Turnaround(models.TextChoices):
        STANDARD = "standard", "Standard"
        SAME_DAY = "same_day", "Same-Day"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    item = models.ForeignKey(
        LaundryItem, on_delete=models.PROTECT, related_name="prices"
    )

    service = models.ForeignKey(
        LaundryService, on_delete=models.PROTECT, related_name="prices"
    )

    turnaround = models.CharField(
        max_length=20, choices=Turnaround.choices, default=Turnaround.STANDARD
    )

    price = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0)]
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "laundry_service_prices"

        constraints = [
            models.UniqueConstraint(
                fields=["item", "service", "turnaround"],
                name="unique_laundry_service_price",
            ),
            models.CheckConstraint(
                condition=models.Q(price__gte=0), name="service_price_nonnegative"
            ),
        ]

    def __str__(self):
        return (
            f"{self.item.name} - "
            f"{self.service.name} - "
            f"{self.turnaround}: ₦{self.price}"
        )
