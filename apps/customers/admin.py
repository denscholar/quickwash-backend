from django.contrib import admin
from .models import CustomerAddress


@admin.register(CustomerAddress)
class CustomerAddressAdmin(admin.ModelAdmin):

    list_display = [
        "customer",
        "label",
        "street_address",
        "city",
        "state",
        "is_default",
        "is_active",
    ]

    list_filter = [
        "label",
        "state",
        "is_default",
        "is_active",
    ]

    search_fields = [
        "customer__phone_number",
        "street_address",
        "city",
    ]

    readonly_fields = [
        "created_at",
        "updated_at",
    ]
