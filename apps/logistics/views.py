from django.shortcuts import render

from django.shortcuts import get_object_or_404

from rest_framework import (
    generics,
    status,
    viewsets,
)

from rest_framework.decorators import action
from rest_framework.response import Response

from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
)

from apps.accounts.models import CustomUser

from .models import (
    RiderProfile,
    PickupAssignment,
)

from .serializers import (
    RiderProfileSerializer,
    AssignRiderSerializer,
    ReassignRiderSerializer,
    ConfirmPickupSerializer,
    PickupAssignmentSerializer,
)

from .permissions import (
    IsLogisticsManager,
    CanAccessPickupAssignments,
)

from .services import (
    assign_rider,
    reassign_rider,
    confirm_pickup,
)


@extend_schema(
    tags=["Rider Management"],
    summary="List available riders",
    responses={200: RiderProfileSerializer(many=True)},
)
class AvailableRidersView(generics.ListAPIView):

    serializer_class = RiderProfileSerializer

    permission_classes = [IsLogisticsManager]

    def get_queryset(self):

        return RiderProfile.objects.select_related("user").filter(
            user__role=CustomUser.UserRole.RIDER,
            user__is_active=True,
            user__is_phone_verified=True,
            is_approved=True,
            availability=RiderProfile.Availability.AVAILABLE,
        )


@extend_schema(
    tags=["Pickup Assignments"],
    summary="Assign rider to confirmed pickup booking",
    request=AssignRiderSerializer,
    responses={201: PickupAssignmentSerializer},
)
class AssignRiderView(generics.GenericAPIView):

    serializer_class = AssignRiderSerializer

    permission_classes = [IsLogisticsManager]

    def post(self, request):

        serializer = self.get_serializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        assignment = assign_rider(
            booking_id=serializer.validated_data["booking"].id,
            rider_id=serializer.validated_data["rider"].id,
            assigned_by=request.user,
            notes=serializer.validated_data.get("notes", ""),
        )

        return Response(
            PickupAssignmentSerializer(assignment).data, status=status.HTTP_201_CREATED
        )


@extend_schema_view(
    list=extend_schema(tags=["Pickup Assignments"], summary="List pickup assignments"),
    retrieve=extend_schema(
        tags=["Pickup Assignments"], summary="Retrieve pickup assignment"
    ),
)
class PickupAssignmentViewSet(viewsets.ReadOnlyModelViewSet):

    serializer_class = PickupAssignmentSerializer

    permission_classes = [CanAccessPickupAssignments]

    queryset = PickupAssignment.objects.select_related(
        "booking", "rider", "rider__user", "assigned_by"
    ).prefetch_related("history")

    def get_queryset(self):

        queryset = super().get_queryset()

        user = self.request.user

        management_roles = [
            CustomUser.UserRole.LAUNDRY_MANAGER,
            CustomUser.UserRole.ADMIN,
            CustomUser.UserRole.SUPER_ADMIN,
        ]

        if user.role in management_roles:
            return queryset

        return queryset.filter(rider__user=user)

    @extend_schema(
        tags=["Pickup Assignments"],
        summary="Reassign pickup to another rider",
        request=ReassignRiderSerializer,
        responses={200: PickupAssignmentSerializer},
    )
    @action(
        detail=True,
        methods=["post"],
        url_path="reassign",
        permission_classes=[IsLogisticsManager],
    )
    def reassign(self, request, pk=None):

        assignment = self.get_object()

        serializer = ReassignRiderSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        updated_assignment = reassign_rider(
            assignment_id=assignment.id,
            new_rider_id=serializer.validated_data["rider"].id,
            performed_by=request.user,
            reason=serializer.validated_data["reason"],
        )

        return Response(
            PickupAssignmentSerializer(updated_assignment).data,
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Pickup Assignments"],
        summary="Confirm laundry pickup",
        request=ConfirmPickupSerializer,
        responses={200: PickupAssignmentSerializer},
    )
    @action(detail=True, methods=["post"], url_path="confirm-pickup")
    def confirm_pickup_action(self, request, pk=None):

        assignment = self.get_object()

        if request.user.role != CustomUser.UserRole.RIDER:
            return Response(
                {"message": "Only assigned riders can confirm pickups."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = ConfirmPickupSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        updated_assignment = confirm_pickup(
            assignment_id=assignment.id,
            rider_user=request.user,
            pickup_notes=serializer.validated_data.get("pickup_notes", ""),
        )

        return Response(
            PickupAssignmentSerializer(updated_assignment).data,
            status=status.HTTP_200_OK,
        )
