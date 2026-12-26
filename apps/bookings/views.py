from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from django.db import transaction
from django.utils import timezone
from datetime import date
from rest_framework.exceptions import ValidationError

from drf_spectacular.utils import (
    extend_schema,
    OpenApiParameter,
)

from rest_framework import (
    viewsets,
    status,
)

from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
)

from apps.accounts.models import CustomUser
from apps.bookings.services import get_slot_availability

from .models import PickupBooking, ServiceArea

from .serializers import (
    AvailableSlotSerializer,
    PickupBookingCreateSerializer,
    PickupBookingDetailSerializer,
    CancelBookingSerializer,
    ServiceAreaSerializer,
)

from .permissions import CanAccessPickupBookings

MANAGEMENT_ROLES = [
    CustomUser.UserRole.LAUNDRY_MANAGER,
    CustomUser.UserRole.ADMIN,
    CustomUser.UserRole.SUPER_ADMIN,
]


@extend_schema_view(
    list=extend_schema(
        tags=["Pickup Bookings"],
        summary="List pickup bookings",
        responses={200: PickupBookingDetailSerializer(many=True)},
    ),
    retrieve=extend_schema(
        tags=["Pickup Bookings"],
        summary="Retrieve pickup booking",
        responses={200: PickupBookingDetailSerializer},
    ),
    create=extend_schema(
        tags=["Pickup Bookings"],
        summary="Create pickup booking",
        request=PickupBookingCreateSerializer,
        responses={201: PickupBookingDetailSerializer},
    ),
)


# =================================================
# PickupBooking
# =================================================

class PickupBookingViewSet(viewsets.GenericViewSet):

    permission_classes = [CanAccessPickupBookings]

    queryset = PickupBooking.objects.select_related("customer", "pickup_address")

    serializer_class = PickupBookingDetailSerializer

    def get_queryset(self):

        queryset = super().get_queryset()

        user = self.request.user

        if user.role in MANAGEMENT_ROLES:
            return queryset

        return queryset.filter(customer=user)

    def get_serializer_class(self):

        if self.action == "create":
            return PickupBookingCreateSerializer

        if self.action == "cancel":
            return CancelBookingSerializer

        return PickupBookingDetailSerializer

    def list(self, request):

        queryset = self.filter_queryset(self.get_queryset())

        page = self.paginate_queryset(queryset)

        if page is not None:

            serializer = PickupBookingDetailSerializer(page, many=True)

            return self.get_paginated_response(serializer.data)

        serializer = PickupBookingDetailSerializer(queryset, many=True)

        return Response(serializer.data)

    def retrieve(self, request, pk=None):

        booking = self.get_object()

        serializer = PickupBookingDetailSerializer(booking)

        return Response(serializer.data)

    def create(self, request):

        if request.user.role != CustomUser.UserRole.CUSTOMER:
            raise PermissionDenied("Only customers can create online pickup bookings.")

        serializer = PickupBookingCreateSerializer(
            data=request.data, context={"request": request}
        )

        serializer.is_valid(raise_exception=True)

        booking = serializer.save()

        return Response(
            PickupBookingDetailSerializer(booking).data, status=status.HTTP_201_CREATED
        )

    @extend_schema(
        tags=["Pickup Bookings"],
        summary="Cancel pickup booking",
        request=CancelBookingSerializer,
        responses={200: PickupBookingDetailSerializer},
    )
    @action(detail=True, methods=["post"], url_path="cancel")
    def cancel(self, request, pk=None):

        serializer = CancelBookingSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        with transaction.atomic():

            booking = self.get_queryset().select_for_update().get(pk=pk)

            if booking.customer_id != request.user.pk:
                raise PermissionDenied(
                    "Only the booking owner can cancel this booking."
                )

            allowed_statuses = [
                PickupBooking.BookingStatus.PENDING,
                PickupBooking.BookingStatus.CONFIRMED,
            ]

            if booking.status not in allowed_statuses:

                return Response(
                    {"message": ("This booking can no longer be cancelled.")},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            booking.status = PickupBooking.BookingStatus.CANCELLED

            booking.cancelled_at = timezone.now()

            booking.cancellation_reason = serializer.validated_data.get("reason", "")

            booking.save(
                update_fields=[
                    "status",
                    "cancelled_at",
                    "cancellation_reason",
                    "updated_at",
                ]
            )

        return Response(
            PickupBookingDetailSerializer(booking).data, status=status.HTTP_200_OK
        )

    @extend_schema(
        tags=["Pickup Bookings"],
        summary="Confirm pickup booking",
        request=None,
        responses={200: PickupBookingDetailSerializer},
    )
    @action(detail=True, methods=["post"], url_path="confirm")
    def confirm(self, request, pk=None):

        if request.user.role not in MANAGEMENT_ROLES:
            raise PermissionDenied("Only authorized managers can confirm bookings.")

        with transaction.atomic():

            booking = self.get_queryset().select_for_update().get(pk=pk)

            if booking.status != PickupBooking.BookingStatus.PENDING:

                return Response(
                    {"message": ("Only pending bookings can be confirmed.")},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            booking.status = PickupBooking.BookingStatus.CONFIRMED

            booking.save(
                update_fields=[
                    "status",
                    "updated_at",
                ]
            )

        return Response(
            PickupBookingDetailSerializer(booking).data, status=status.HTTP_200_OK
        )


# =================================================
# ServiceAreaListView
# =================================================

class ServiceAreaListView(APIView):

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Pickup Service Areas"],
        summary="List supported pickup locations",
        responses={200: ServiceAreaSerializer(many=True)},
    )
    def get(self, request):

        areas = ServiceArea.objects.filter(is_active=True).order_by("name")

        serializer = ServiceAreaSerializer(areas, many=True)

        return Response(serializer.data)

# =======================================================
# AvailablePickupSlotsView
# =======================================================

class AvailablePickupSlotsView(APIView):

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Pickup Availability"],
        summary="Check available pickup slots",
        parameters=[
            OpenApiParameter(
                name="date",
                type=str,
                location=OpenApiParameter.QUERY,
                required=True,
                description="Pickup date in YYYY-MM-DD format.",
            )
        ],
        responses={200: AvailableSlotSerializer(many=True)},
    )
    def get(self, request):

        date_value = request.query_params.get("date")

        if not date_value:
            raise ValidationError({"date": "Pickup date is required."})

        try:
            pickup_date = date.fromisoformat(date_value)

        except ValueError:
            raise ValidationError({"date": "Use YYYY-MM-DD format."})

        if pickup_date < timezone.localdate():
            raise ValidationError({"date": "Pickup date cannot be in the past."})

        slots = []

        for slot, label in PickupBooking.PickupTimeSlot.choices:

            availability = get_slot_availability(pickup_date, slot)

            slots.append(
                {
                    "slot": slot,
                    **availability,
                }
            )

        return Response(AvailableSlotSerializer(slots, many=True).data)
