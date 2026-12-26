from decimal import Decimal

from rest_framework import serializers

from apps.accounts.models import CustomUser
from apps.bookings.models import PickupBooking
from apps.laundry_services.models import (
    LaundryItem,
    LaundryService,
)

from .models import (
    LaundryOrder,
    LaundryAssessment,
    LaundryAssessmentItem,
    LaundryPriceDispute,
)


class OnlineLaundryReceiptSerializer(serializers.Serializer):

    booking = serializers.PrimaryKeyRelatedField(queryset=PickupBooking.objects.all())

    intake_bag_count = serializers.IntegerField(min_value=1)

    intake_notes = serializers.CharField(
        required=False, allow_blank=True, max_length=2000
    )


class WalkInLaundryReceiptSerializer(serializers.Serializer):

    customer = serializers.PrimaryKeyRelatedField(
        queryset=CustomUser.objects.filter(
            role=CustomUser.UserRole.CUSTOMER, is_active=True
        )
    )

    turnaround = serializers.ChoiceField(
        choices=[
            ("standard", "Standard"),
            ("same_day", "Same-Day"),
        ]
    )

    intake_bag_count = serializers.IntegerField(min_value=1)

    intake_notes = serializers.CharField(
        required=False, allow_blank=True, max_length=2000
    )


class AssessmentItemInputSerializer(serializers.Serializer):

    laundry_item = serializers.PrimaryKeyRelatedField(
        queryset=LaundryItem.objects.filter(is_active=True)
    )

    service = serializers.PrimaryKeyRelatedField(
        queryset=LaundryService.objects.filter(is_active=True)
    )

    quantity = serializers.IntegerField(min_value=1)

    condition = serializers.ChoiceField(
        choices=LaundryAssessmentItem.Condition.choices,
        default=LaundryAssessmentItem.Condition.GOOD,
    )

    condition_notes = serializers.CharField(
        required=False, allow_blank=True, max_length=1000
    )


class CreateAssessmentSerializer(serializers.Serializer):

    items = AssessmentItemInputSerializer(many=True, allow_empty=False)

    assessment_notes = serializers.CharField(
        required=False, allow_blank=True, max_length=2000
    )


class AssessmentItemDetailSerializer(serializers.ModelSerializer):

    laundry_item_name = serializers.CharField(
        source="laundry_item.name", read_only=True
    )

    service_name = serializers.CharField(source="service.name", read_only=True)

    class Meta:
        model = LaundryAssessmentItem

        fields = [
            "id",
            "laundry_item",
            "laundry_item_name",
            "service",
            "service_name",
            "quantity",
            "condition",
            "condition_notes",
            "unit_price",
            "line_total",
        ]


class AssessmentDetailSerializer(serializers.ModelSerializer):

    items = AssessmentItemDetailSerializer(many=True, read_only=True)

    class Meta:
        model = LaundryAssessment

        fields = [
            "id",
            "order",
            "version",
            "status",
            "assessed_by",
            "items",
            "subtotal",
            "additional_charges",
            "total_amount",
            "assessment_notes",
            "submitted_at",
            "approved_at",
            "created_at",
        ]


class LaundryOrderSerializer(serializers.ModelSerializer):

    customer_name = serializers.CharField(source="customer.full_name", read_only=True)

    class Meta:
        model = LaundryOrder

        fields = [
            "id",
            "order_reference",
            "customer",
            "customer_name",
            "booking",
            "order_type",
            "turnaround",
            "status",
            "received_by",
            "received_at",
            "intake_bag_count",
            "intake_notes",
            "created_at",
            "updated_at",
        ]


class DisputeAssessmentSerializer(serializers.Serializer):

    reason = serializers.CharField(min_length=10, max_length=2000)


class ResolveDisputeSerializer(serializers.Serializer):

    resolution_notes = serializers.CharField(min_length=10, max_length=2000)


class LaundryPriceDisputeSerializer(serializers.ModelSerializer):

    class Meta:
        model = LaundryPriceDispute

        fields = [
            "id",
            "assessment",
            "customer",
            "reason",
            "status",
            "resolution_notes",
            "resolved_by",
            "created_at",
            "resolved_at",
        ]
