from datetime import datetime, time

from django.utils import timezone

from rest_framework import serializers

from apps.bookings.services import create_pickup_booking
from apps.customers.models import CustomerAddress

from .models import PickupBooking, ServiceArea

PICKUP_SLOT_STARTS = {
    PickupBooking.PickupTimeSlot.MORNING: time(8, 0),
    PickupBooking.PickupTimeSlot.AFTERNOON: time(12, 0),
    PickupBooking.PickupTimeSlot.EVENING: time(16, 0),
}


class PickupBookingCreateSerializer(serializers.ModelSerializer):

    pickup_address = serializers.PrimaryKeyRelatedField(
        queryset=CustomerAddress.objects.none()
    )

    class Meta:
        model = PickupBooking

        fields = [
            "pickup_address",
            "turnaround",
            "pickup_date",
            "pickup_time_slot",
            "pickup_instructions",
        ]

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        request = self.context.get("request")

        if request and request.user.is_authenticated:

            self.fields["pickup_address"].queryset = CustomerAddress.objects.filter(
                customer=request.user, is_active=True
            )

    def validate(self, attrs):

        pickup_date = attrs["pickup_date"]

        pickup_time_slot = attrs["pickup_time_slot"]

        today = timezone.localdate()

        if pickup_date < today:
            raise serializers.ValidationError(
                {"pickup_date": ("Pickup date cannot be in the past.")}
            )

        if pickup_date == today:

            slot_start = PICKUP_SLOT_STARTS[pickup_time_slot]

            local_now = timezone.localtime()

            slot_start_datetime = timezone.make_aware(
                datetime.combine(pickup_date, slot_start),
                timezone.get_current_timezone(),
            )

            if slot_start_datetime <= local_now:

                raise serializers.ValidationError(
                    {"pickup_time_slot": ("This pickup time slot has already started.")}
                )

        return attrs

    def create(self, validated_data):

        request = self.context["request"]

        address = validated_data["pickup_address"]

        return create_pickup_booking(
            customer=request.user,
            address=address,
            turnaround=validated_data["turnaround"],
            pickup_date=validated_data["pickup_date"],
            pickup_time_slot=validated_data["pickup_time_slot"],
            pickup_instructions=validated_data.get("pickup_instructions", ""),
        )


class PickupBookingDetailSerializer(serializers.ModelSerializer):

    customer_name = serializers.CharField(source="customer.full_name", read_only=True)

    class Meta:
        model = PickupBooking

        fields = [
            "id",
            "booking_reference",
            "customer",
            "customer_name",
            "booking_type",
            "pickup_address",
            "pickup_address_snapshot",
            "turnaround",
            "pickup_date",
            "pickup_time_slot",
            "pickup_instructions",
            "status",
            "cancelled_at",
            "cancellation_reason",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields


class CancelBookingSerializer(serializers.Serializer):

    reason = serializers.CharField(required=False, allow_blank=True, max_length=500)


class ServiceAreaSerializer(serializers.ModelSerializer):

    class Meta:
        model = ServiceArea

        fields = [
            "id",
            "name",
            "city",
            "state",
        ]


class AvailableSlotSerializer(serializers.Serializer):
    slot = serializers.CharField()
    capacity = serializers.IntegerField()
    booked = serializers.IntegerField()
    remaining = serializers.IntegerField()
    available = serializers.BooleanField()
