from django.db import models
import uuid

from django.conf import settings
from django.db import models


class CustomerAddress(models.Model):

    class AddressLabel(models.TextChoices):
        HOME = "home", "Home"
        OFFICE = "office", "Office"
        OTHER = "other", "Other"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="addresses"
    )
    service_area = models.ForeignKey(
        "bookings.ServiceArea",
        on_delete=models.PROTECT,
        related_name="customer_addresses",
        null=True,
        blank=True,
    )

    label = models.CharField(
        max_length=20, choices=AddressLabel.choices, default=AddressLabel.HOME
    )

    recipient_name = models.CharField(max_length=150)

    phone_number = models.CharField(max_length=20)

    street_address = models.CharField(max_length=255)

    apartment = models.CharField(max_length=100, blank=True)

    landmark = models.CharField(max_length=255, blank=True)

    city = models.CharField(max_length=100)

    state = models.CharField(max_length=100)

    country = models.CharField(max_length=100, default="Nigeria")

    is_default = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "customer_addresses"

        ordering = ["-is_default", "-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["customer"],
                condition=models.Q(is_default=True, is_active=True),
                name="unique_active_default_address",
            )
        ]

    def __str__(self):
        return f"{self.customer.phone_number} - " f"{self.street_address}, {self.city}"
