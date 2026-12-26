from django.contrib import admin

from .models import (
    LaundryOrder,
    LaundryAssessment,
    LaundryAssessmentItem,
    LaundryPriceDispute,
)


class LaundryAssessmentItemInline(admin.TabularInline):

    model = LaundryAssessmentItem

    extra = 0

    readonly_fields = [
        "laundry_item",
        "service",
        "quantity",
        "condition",
        "condition_notes",
        "unit_price",
        "line_total",
    ]

    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(LaundryOrder)
class LaundryOrderAdmin(admin.ModelAdmin):

    list_display = [
        "order_reference",
        "customer",
        "order_type",
        "turnaround",
        "status",
        "received_by",
        "received_at",
    ]

    list_filter = [
        "order_type",
        "turnaround",
        "status",
    ]

    search_fields = [
        "order_reference",
        "customer__phone_number",
    ]

    readonly_fields = [
        "order_reference",
        "created_at",
        "updated_at",
    ]


@admin.register(LaundryAssessment)
class LaundryAssessmentAdmin(admin.ModelAdmin):

    list_display = [
        "order",
        "version",
        "status",
        "subtotal",
        "total_amount",
        "assessed_by",
    ]

    list_filter = [
        "status",
        "version",
    ]

    readonly_fields = [
        "subtotal",
        "total_amount",
        "submitted_at",
        "approved_at",
        "created_at",
        "updated_at",
    ]

    inlines = [LaundryAssessmentItemInline]


@admin.register(LaundryPriceDispute)
class LaundryPriceDisputeAdmin(admin.ModelAdmin):

    list_display = [
        "assessment",
        "customer",
        "status",
        "resolved_by",
        "created_at",
    ]

    list_filter = [
        "status",
        "created_at",
    ]

    readonly_fields = [
        "created_at",
        "resolved_at",
    ]
