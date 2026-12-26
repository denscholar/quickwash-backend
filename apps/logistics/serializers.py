from rest_framework import serializers

from apps.accounts.models import CustomUser
from apps.bookings.models import PickupBooking

from .models import (
    RiderProfile,
    PickupAssignment,
    PickupAssignmentHistory,
)


class RiderProfileSerializer(serializers.ModelSerializer):

    full_name = serializers.CharField(source="user.full_name", read_only=True)

    phone_number = serializers.CharField(source="user.phone_number", read_only=True)

    class Meta:
        model = RiderProfile

        fields = [
            "id",
            "user",
            "full_name",
            "phone_number",
            "vehicle_type",
            "vehicle_registration_number",
            "availability",
            "is_approved",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields


class AssignRiderSerializer(serializers.Serializer):

    booking = serializers.PrimaryKeyRelatedField(queryset=PickupBooking.objects.all())

    rider = serializers.PrimaryKeyRelatedField(queryset=RiderProfile.objects.all())

    notes = serializers.CharField(required=False, allow_blank=True, max_length=500)


class ReassignRiderSerializer(serializers.Serializer):

    rider = serializers.PrimaryKeyRelatedField(queryset=RiderProfile.objects.all())

    reason = serializers.CharField(max_length=500)


class ConfirmPickupSerializer(serializers.Serializer):

    pickup_notes = serializers.CharField(
        required=False, allow_blank=True, max_length=1000
    )


class PickupAssignmentHistorySerializer(serializers.ModelSerializer):

    performed_by_phone = serializers.CharField(
        source="performed_by.phone_number", read_only=True
    )

    class Meta:
        model = PickupAssignmentHistory

        fields = [
            "id",
            "event_type",
            "performed_by",
            "performed_by_phone",
            "previous_rider",
            "new_rider",
            "notes",
            "created_at",
        ]


class PickupAssignmentSerializer(serializers.ModelSerializer):

    booking_reference = serializers.CharField(
        source="booking.booking_reference", read_only=True
    )

    pickup_date = serializers.DateField(source="booking.pickup_date", read_only=True)

    pickup_time_slot = serializers.CharField(
        source="booking.pickup_time_slot", read_only=True
    )

    pickup_address = serializers.JSONField(
        source="booking.pickup_address_snapshot", read_only=True
    )

    rider_details = RiderProfileSerializer(source="rider", read_only=True)

    history = PickupAssignmentHistorySerializer(many=True, read_only=True)

    class Meta:
        model = PickupAssignment

        fields = [
            "id",
            "booking",
            "booking_reference",
            "pickup_date",
            "pickup_time_slot",
            "pickup_address",
            "rider",
            "rider_details",
            "assigned_by",
            "status",
            "assigned_at",
            "picked_up_at",
            "pickup_notes",
            "history",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields
