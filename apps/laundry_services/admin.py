from django.contrib import admin

from django.contrib import admin

from .models import (
    LaundryCategory,
    LaundryItem,
    LaundryService,
    ServicePrice,
)


@admin.register(LaundryCategory)
class LaundryCategoryAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "is_active",
        "created_at",
    )

    search_fields = ("name",)

    list_filter = ("is_active",)


@admin.register(LaundryItem)
class LaundryItemAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "category",
        "is_active",
    )

    search_fields = ("name",)

    list_filter = (
        "category",
        "is_active",
    )


@admin.register(LaundryService)
class LaundryServiceAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "is_active",
    )

    search_fields = ("name",)

    list_filter = ("is_active",)


@admin.register(ServicePrice)
class ServicePriceAdmin(admin.ModelAdmin):

    list_display = (
        "item",
        "service",
        "turnaround",
        "price",
        "is_active",
    )

    list_filter = (
        "service",
        "turnaround",
        "is_active",
    )

    search_fields = (
        "item__name",
        "service__name",
    )
