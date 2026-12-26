from rest_framework import serializers

from .models import (
    LaundryCategory,
    LaundryItem,
    LaundryService,
    ServicePrice,
)


class LaundryCategorySerializer(serializers.ModelSerializer):

    class Meta:
        model = LaundryCategory

        fields = [
            "id",
            "name",
            "description",
            "is_active",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
        ]


class LaundryItemSerializer(serializers.ModelSerializer):

    category_name = serializers.CharField(
        source="category.name",
        read_only=True
    )

    class Meta:
        model = LaundryItem

        fields = [
            "id",
            "category",
            "category_name",
            "name",
            "description",
            "is_active",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
        ]


class LaundryServiceSerializer(serializers.ModelSerializer):

    class Meta:
        model = LaundryService

        fields = [
            "id",
            "name",
            "description",
            "is_active",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
        ]


class ServicePriceSerializer(serializers.ModelSerializer):

    item_name = serializers.CharField(
        source="item.name",
        read_only=True
    )

    service_name = serializers.CharField(
        source="service.name",
        read_only=True
    )

    class Meta:
        model = ServicePrice

        fields = [
            "id",
            "item",
            "item_name",
            "service",
            "service_name",
            "turnaround",
            "price",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]