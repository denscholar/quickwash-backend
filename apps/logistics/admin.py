from django.contrib import admin

from .models import (
    RiderProfile,
    PickupAssignment,
    PickupAssignmentHistory,
)


@admin.register(RiderProfile)
class RiderProfileAdmin(admin.ModelAdmin):

    list_display = [
        "user",
        "vehicle_type",
        "availability",
        "is_approved",
        "created_at",
    ]

    list_filter = [
        "vehicle_type",
        "availability",
        "is_approved",
    ]

    search_fields = [
        "user__phone_number",
        "user__first_name",
        "user__last_name",
    ]


@admin.register(PickupAssignment)
class PickupAssignmentAdmin(admin.ModelAdmin):

    list_display = [
        "booking",
        "rider",
        "status",
        "assigned_by",
        "assigned_at",
        "picked_up_at",
    ]

    list_filter = [
        "status",
        "assigned_at",
    ]

    search_fields = [
        "booking__booking_reference",
        "rider__user__phone_number",
    ]

    readonly_fields = [
        "assigned_at",
        "picked_up_at",
        "created_at",
        "updated_at",
    ]


@admin.register(PickupAssignmentHistory)
class PickupAssignmentHistoryAdmin(admin.ModelAdmin):

    list_display = [
        "assignment",
        "event_type",
        "performed_by",
        "created_at",
    ]

    list_filter = [
        "event_type",
        "created_at",
    ]

    readonly_fields = [
        "assignment",
        "event_type",
        "performed_by",
        "previous_rider",
        "new_rider",
        "notes",
        "created_at",
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
