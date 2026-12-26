from django.db import transaction
from django.utils import timezone

from rest_framework.exceptions import ValidationError

from apps.accounts.models import CustomUser
from apps.bookings.models import PickupBooking

from .models import (
    RiderProfile,
    PickupAssignment,
    PickupAssignmentHistory,
)


def validate_rider(rider):

    if rider.user.role != CustomUser.UserRole.RIDER:
        raise ValidationError({"rider": "Selected user is not a rider."})

    if not rider.user.is_active:
        raise ValidationError({"rider": "Rider account is inactive."})

    if not rider.user.is_phone_verified:
        raise ValidationError({"rider": "Rider phone number is not verified."})

    if not rider.is_approved:
        raise ValidationError({"rider": "Rider has not been approved."})

    if rider.availability != RiderProfile.Availability.AVAILABLE:
        raise ValidationError({"rider": "Rider is not currently available."})


def assign_rider(*, booking_id, rider_id, assigned_by, notes=""):

    with transaction.atomic():

        booking = PickupBooking.objects.select_for_update().get(pk=booking_id)

        rider = (
            RiderProfile.objects.select_related("user")
            .select_for_update()
            .get(pk=rider_id)
        )

        if booking.booking_type != PickupBooking.BookingType.ONLINE:
            raise ValidationError({"booking": "Only online pickups can be assigned."})

        if booking.status != PickupBooking.BookingStatus.CONFIRMED:
            raise ValidationError(
                {"booking": "Only confirmed bookings can be assigned."}
            )

        validate_rider(rider)

        if PickupAssignment.objects.filter(booking=booking).exists():
            raise ValidationError(
                {"booking": "This booking already has an assignment."}
            )

        assignment = PickupAssignment.objects.create(
            booking=booking,
            rider=rider,
            assigned_by=assigned_by,
            status=PickupAssignment.AssignmentStatus.ASSIGNED,
        )

        booking.status = PickupBooking.BookingStatus.RIDER_ASSIGNED
        booking.save(update_fields=["status", "updated_at"])

        PickupAssignmentHistory.objects.create(
            assignment=assignment,
            event_type=PickupAssignmentHistory.EventType.ASSIGNED,
            performed_by=assigned_by,
            new_rider=rider,
            notes=notes,
        )

        return assignment


def reassign_rider(*, assignment_id, new_rider_id, performed_by, reason):

    with transaction.atomic():

        assignment = (
            PickupAssignment.objects.select_for_update()
            .select_related("booking")
            .get(pk=assignment_id)
        )

        if assignment.status != PickupAssignment.AssignmentStatus.ASSIGNED:
            raise ValidationError(
                {"assignment": "Only active assignments can be reassigned."}
            )

        if assignment.booking.status != (PickupBooking.BookingStatus.RIDER_ASSIGNED):
            raise ValidationError({"booking": "Booking is not awaiting pickup."})

        new_rider = (
            RiderProfile.objects.select_related("user")
            .select_for_update()
            .get(pk=new_rider_id)
        )

        validate_rider(new_rider)

        if assignment.rider_id == new_rider.id:
            raise ValidationError({"rider": "This rider is already assigned."})

        previous_rider = assignment.rider

        assignment.rider = new_rider
        assignment.assigned_by = performed_by
        assignment.assigned_at = timezone.now()

        assignment.save(
            update_fields=[
                "rider",
                "assigned_by",
                "assigned_at",
                "updated_at",
            ]
        )

        PickupAssignmentHistory.objects.create(
            assignment=assignment,
            event_type=PickupAssignmentHistory.EventType.REASSIGNED,
            performed_by=performed_by,
            previous_rider=previous_rider,
            new_rider=new_rider,
            notes=reason,
        )

        return assignment


def confirm_pickup(*, assignment_id, rider_user, pickup_notes=""):

    with transaction.atomic():

        assignment = (
            PickupAssignment.objects.select_for_update()
            .select_related("booking", "rider__user")
            .get(pk=assignment_id)
        )

        if assignment.rider.user_id != rider_user.id:
            raise ValidationError({"assignment": "This pickup is not assigned to you."})

        if assignment.status != PickupAssignment.AssignmentStatus.ASSIGNED:
            raise ValidationError({"assignment": "Pickup has already been processed."})

        if assignment.booking.status != (PickupBooking.BookingStatus.RIDER_ASSIGNED):
            raise ValidationError({"booking": "Booking is not awaiting pickup."})

        now = timezone.now()

        assignment.status = PickupAssignment.AssignmentStatus.PICKED_UP

        assignment.picked_up_at = now
        assignment.pickup_notes = pickup_notes

        assignment.save(
            update_fields=[
                "status",
                "picked_up_at",
                "pickup_notes",
                "updated_at",
            ]
        )

        booking = assignment.booking

        booking.status = PickupBooking.BookingStatus.PICKED_UP

        booking.save(update_fields=["status", "updated_at"])

        PickupAssignmentHistory.objects.create(
            assignment=assignment,
            event_type=PickupAssignmentHistory.EventType.PICKED_UP,
            performed_by=rider_user,
            notes=pickup_notes,
        )

        return assignment
