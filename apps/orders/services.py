from decimal import Decimal

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from rest_framework.exceptions import ValidationError

from apps.accounts.models import CustomUser
from apps.bookings.models import PickupBooking
from apps.laundry_services.models import ServicePrice

from .models import (
    LaundryOrder,
    LaundryAssessment,
    LaundryAssessmentItem,
    LaundryPriceDispute,
)


def receive_online_laundry(
    *, booking_id, received_by, intake_bag_count, intake_notes=""
):

    with transaction.atomic():

        booking = PickupBooking.objects.select_for_update().get(pk=booking_id)

        if booking.status != PickupBooking.BookingStatus.PICKED_UP:
            raise ValidationError(
                {"booking": ("Laundry must be picked up before facility receipt.")}
            )

        if LaundryOrder.objects.filter(booking=booking).exists():
            raise ValidationError({"booking": "Laundry has already been received."})

        return LaundryOrder.objects.create(
            customer=booking.customer,
            booking=booking,
            order_type=LaundryOrder.OrderType.ONLINE,
            turnaround=booking.turnaround,
            received_by=received_by,
            intake_bag_count=intake_bag_count,
            intake_notes=intake_notes,
            status=LaundryOrder.Status.RECEIVED,
        )


def receive_walk_in_laundry(
    *, customer, turnaround, received_by, intake_bag_count, intake_notes=""
):

    return LaundryOrder.objects.create(
        customer=customer,
        booking=None,
        order_type=LaundryOrder.OrderType.WALK_IN,
        turnaround=turnaround,
        received_by=received_by,
        intake_bag_count=intake_bag_count,
        intake_notes=intake_notes,
        status=LaundryOrder.Status.RECEIVED,
    )


def create_assessment(*, order_id, assessed_by, items, assessment_notes=""):

    with transaction.atomic():

        order = LaundryOrder.objects.select_for_update().get(pk=order_id)

        allowed_statuses = [
            LaundryOrder.Status.RECEIVED,
            LaundryOrder.Status.ASSESSING,
        ]

        if order.status not in allowed_statuses:
            raise ValidationError({"order": "This order cannot be assessed."})

        latest = LaundryAssessment.objects.filter(order=order).aggregate(
            max_version=Max("version")
        )

        version = (latest["max_version"] or 0) + 1

        assessment = LaundryAssessment.objects.create(
            order=order,
            version=version,
            assessed_by=assessed_by,
            assessment_notes=assessment_notes,
        )

        subtotal = Decimal("0.00")

        for item_data in items:

            price_record = ServicePrice.objects.filter(
                item=item_data["laundry_item"],
                service=item_data["service"],
                turnaround=order.turnaround,
                is_active=True,
                item__is_active=True,
                service__is_active=True,
                item__category__is_active=True,
            ).first()

            if not price_record:
                raise ValidationError(
                    {
                        "items": (
                            "No active price exists for one "
                            "of the selected clothing services."
                        )
                    }
                )

            quantity = item_data["quantity"]

            unit_price = price_record.price

            line_total = unit_price * quantity

            LaundryAssessmentItem.objects.create(
                assessment=assessment,
                laundry_item=item_data["laundry_item"],
                service=item_data["service"],
                quantity=quantity,
                condition=item_data.get(
                    "condition", LaundryAssessmentItem.Condition.GOOD
                ),
                condition_notes=item_data.get("condition_notes", ""),
                unit_price=unit_price,
                line_total=line_total,
            )

            subtotal += line_total

        assessment.subtotal = subtotal
        assessment.total_amount = subtotal

        assessment.save(
            update_fields=[
                "subtotal",
                "total_amount",
                "updated_at",
            ]
        )

        order.status = LaundryOrder.Status.ASSESSING

        order.save(update_fields=["status", "updated_at"])

        return assessment


def submit_assessment(*, assessment_id):

    with transaction.atomic():

        assessment = (
            LaundryAssessment.objects.select_for_update()
            .select_related("order")
            .get(pk=assessment_id)
        )

        if assessment.status != LaundryAssessment.Status.DRAFT:
            raise ValidationError(
                {"assessment": "Only draft assessments can be submitted."}
            )

        assessment.status = LaundryAssessment.Status.SUBMITTED
        assessment.submitted_at = timezone.now()

        assessment.save(
            update_fields=[
                "status",
                "submitted_at",
                "updated_at",
            ]
        )

        order = assessment.order

        order.status = LaundryOrder.Status.AWAITING_APPROVAL

        order.save(update_fields=["status", "updated_at"])

        return assessment


def approve_assessment(*, assessment_id, customer):

    with transaction.atomic():

        assessment = (
            LaundryAssessment.objects.select_for_update()
            .select_related("order")
            .get(pk=assessment_id)
        )

        if assessment.order.customer_id != customer.id:
            raise ValidationError({"assessment": "You cannot approve this assessment."})

        if assessment.status != LaundryAssessment.Status.SUBMITTED:
            raise ValidationError({"assessment": "This assessment cannot be approved."})

        assessment.status = LaundryAssessment.Status.APPROVED
        assessment.approved_at = timezone.now()

        assessment.save(
            update_fields=[
                "status",
                "approved_at",
                "updated_at",
            ]
        )

        order = assessment.order

        order.status = LaundryOrder.Status.AWAITING_PAYMENT

        order.save(update_fields=["status", "updated_at"])

        return assessment


def dispute_assessment(*, assessment_id, customer, reason):

    with transaction.atomic():

        assessment = (
            LaundryAssessment.objects.select_for_update()
            .select_related("order")
            .get(pk=assessment_id)
        )

        if assessment.order.customer_id != customer.id:
            raise ValidationError({"assessment": "You cannot dispute this assessment."})

        if assessment.status != LaundryAssessment.Status.SUBMITTED:
            raise ValidationError({"assessment": "This assessment cannot be disputed."})

        dispute = LaundryPriceDispute.objects.create(
            assessment=assessment, customer=customer, reason=reason
        )

        assessment.status = LaundryAssessment.Status.DISPUTED

        assessment.save(update_fields=["status", "updated_at"])

        order = assessment.order

        order.status = LaundryOrder.Status.DISPUTED

        order.save(update_fields=["status", "updated_at"])

        return dispute


def resolve_dispute(*, dispute_id, resolved_by, resolution_notes):

    with transaction.atomic():

        dispute = (
            LaundryPriceDispute.objects.select_for_update()
            .select_related("assessment__order")
            .get(pk=dispute_id)
        )

        if dispute.status != LaundryPriceDispute.Status.OPEN:
            raise ValidationError(
                {"dispute": "This dispute has already been resolved."}
            )

        dispute.status = LaundryPriceDispute.Status.RESOLVED
        dispute.resolved_by = resolved_by
        dispute.resolution_notes = resolution_notes
        dispute.resolved_at = timezone.now()

        dispute.save(
            update_fields=[
                "status",
                "resolved_by",
                "resolution_notes",
                "resolved_at",
            ]
        )

        assessment = dispute.assessment

        assessment.status = LaundryAssessment.Status.SUPERSEDED

        assessment.save(update_fields=["status", "updated_at"])

        order = assessment.order

        order.status = LaundryOrder.Status.ASSESSING

        order.save(update_fields=["status", "updated_at"])

        return dispute
