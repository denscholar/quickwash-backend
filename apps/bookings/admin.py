from django.contrib import admin
from .models import PickupBooking, PickupSlotCapacity, ServiceArea


@admin.register(PickupBooking)
class PickupBookingAdmin(admin.ModelAdmin):

    list_display = [
        "booking_reference",
        "customer",
        "booking_type",
        "turnaround",
        "pickup_date",
        "pickup_time_slot",
        "status",
        "created_at",
    ]

    list_filter = [
        "booking_type",
        "turnaround",
        "status",
        "pickup_date",
    ]

    search_fields = [
        "booking_reference",
        "customer__phone_number",
    ]

    readonly_fields = [
        "booking_reference",
        "pickup_address_snapshot",
        "created_at",
        "updated_at",
    ]






@admin.register(ServiceArea)
class ServiceAreaAdmin(admin.ModelAdmin):

    list_display = [
        "name",
        "city",
        "state",
        "is_active",
    ]

    list_filter = [
        "city",
        "state",
        "is_active",
    ]

    search_fields = [
        "name",
        "city",
        "state",
    ]


@admin.register(PickupSlotCapacity)
class PickupSlotCapacityAdmin(admin.ModelAdmin):

    list_display = [
        "pickup_date",
        "pickup_time_slot",
        "max_bookings",
        "is_active",
    ]

    list_filter = [
        "pickup_date",
        "pickup_time_slot",
        "is_active",
    ]

    ordering = [
        "pickup_date",
        "pickup_time_slot",
    ]
