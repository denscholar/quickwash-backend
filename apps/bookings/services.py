from django.db import transaction
from django.utils import timezone

from rest_framework.exceptions import ValidationError

from .models import (
    PickupBooking,
    PickupSlotCapacity,
)

ACTIVE_BOOKING_STATUSES = [
    PickupBooking.BookingStatus.PENDING,
    PickupBooking.BookingStatus.CONFIRMED,
    PickupBooking.BookingStatus.RIDER_ASSIGNED,
    PickupBooking.BookingStatus.PICKED_UP,
]


def get_slot_availability(pickup_date, pickup_time_slot):

    capacity = PickupSlotCapacity.objects.filter(
        pickup_date=pickup_date, pickup_time_slot=pickup_time_slot, is_active=True
    ).first()

    if not capacity:
        return {
            "available": False,
            "remaining": 0,
            "capacity": 0,
            "booked": 0,
        }

    booked = PickupBooking.objects.filter(
        pickup_date=pickup_date,
        pickup_time_slot=pickup_time_slot,
        status__in=ACTIVE_BOOKING_STATUSES,
    ).count()

    remaining = max(capacity.max_bookings - booked, 0)

    return {
        "available": remaining > 0,
        "remaining": remaining,
        "capacity": capacity.max_bookings,
        "booked": booked,
    }


def create_pickup_booking(
    *,
    customer,
    address,
    turnaround,
    pickup_date,
    pickup_time_slot,
    pickup_instructions=""
):

    with transaction.atomic():

        capacity = (
            PickupSlotCapacity.objects.select_for_update()
            .filter(
                pickup_date=pickup_date,
                pickup_time_slot=pickup_time_slot,
                is_active=True,
            )
            .first()
        )

        if not capacity:
            raise ValidationError(
                {"pickup_time_slot": ("Pickup is unavailable for this date and time.")}
            )

        booked = PickupBooking.objects.filter(
            pickup_date=pickup_date,
            pickup_time_slot=pickup_time_slot,
            status__in=ACTIVE_BOOKING_STATUSES,
        ).count()

        if booked >= capacity.max_bookings:
            raise ValidationError(
                {"pickup_time_slot": ("This pickup slot is fully booked.")}
            )

        if not address.is_active:
            raise ValidationError({"pickup_address": "This address is inactive."})

        if not address.service_area_id:
            raise ValidationError(
                {"pickup_address": ("Please select a supported service area.")}
            )

        if not address.service_area.is_active:
            raise ValidationError(
                {
                    "pickup_address": (
                        "QuickWash pickup is unavailable in this location."
                    )
                }
            )

        snapshot = {
            "label": address.label,
            "recipient_name": address.recipient_name,
            "phone_number": address.phone_number,
            "street_address": address.street_address,
            "apartment": address.apartment,
            "landmark": address.landmark,
            "city": address.city,
            "state": address.state,
            "country": address.country,
            "service_area": address.service_area.name,
        }

        booking = PickupBooking.objects.create(
            customer=customer,
            booking_type=PickupBooking.BookingType.ONLINE,
            pickup_address=address,
            pickup_address_snapshot=snapshot,
            service_area=address.service_area,
            turnaround=turnaround,
            pickup_date=pickup_date,
            pickup_time_slot=pickup_time_slot,
            pickup_instructions=pickup_instructions,
        )

        return booking
