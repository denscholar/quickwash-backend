from django.shortcuts import get_object_or_404

from rest_framework import (
    status,
    viewsets,
)

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
)

from apps.accounts.models import CustomUser

from .models import (
    LaundryOrder,
    LaundryAssessment,
    LaundryPriceDispute,
)

from .serializers import (
    OnlineLaundryReceiptSerializer,
    WalkInLaundryReceiptSerializer,
    CreateAssessmentSerializer,
    LaundryOrderSerializer,
    AssessmentDetailSerializer,
    DisputeAssessmentSerializer,
    ResolveDisputeSerializer,
    LaundryPriceDisputeSerializer,
)

from .permissions import (
    CanReceiveLaundry,
    CanAssessLaundry,
    IsLaundryManager,
    IsVerifiedCustomer,
)

from .services import (
    receive_online_laundry,
    receive_walk_in_laundry,
    create_assessment,
    submit_assessment,
    approve_assessment,
    dispute_assessment,
    resolve_dispute,
)

ASSESSMENT_ROLES = (
    CustomUser.UserRole.LAUNDRY_STAFF,
    CustomUser.UserRole.LAUNDRY_MANAGER,
    CustomUser.UserRole.ADMIN,
    CustomUser.UserRole.SUPER_ADMIN,
)


@extend_schema(
    tags=["Laundry Receipt"],
    summary="Confirm receipt of online laundry",
    request=OnlineLaundryReceiptSerializer,
    responses={201: LaundryOrderSerializer},
)
class ReceiveOnlineLaundryView(APIView):

    permission_classes = [CanReceiveLaundry]

    def post(self, request):

        serializer = OnlineLaundryReceiptSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        order = receive_online_laundry(
            booking_id=serializer.validated_data["booking"].id,
            received_by=request.user,
            intake_bag_count=serializer.validated_data["intake_bag_count"],
            intake_notes=serializer.validated_data.get("intake_notes", ""),
        )

        return Response(
            LaundryOrderSerializer(order).data, status=status.HTTP_201_CREATED
        )


@extend_schema(
    tags=["Laundry Receipt"],
    summary="Create walk-in laundry order",
    request=WalkInLaundryReceiptSerializer,
    responses={201: LaundryOrderSerializer},
)
class ReceiveWalkInLaundryView(APIView):

    permission_classes = [CanReceiveLaundry]

    def post(self, request):

        serializer = WalkInLaundryReceiptSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        order = receive_walk_in_laundry(
            customer=serializer.validated_data["customer"],
            turnaround=serializer.validated_data["turnaround"],
            received_by=request.user,
            intake_bag_count=serializer.validated_data["intake_bag_count"],
            intake_notes=serializer.validated_data.get("intake_notes", ""),
        )

        return Response(
            LaundryOrderSerializer(order).data, status=status.HTTP_201_CREATED
        )


@extend_schema_view(
    list=extend_schema(tags=["Laundry Orders"], summary="List laundry orders"),
    retrieve=extend_schema(tags=["Laundry Orders"], summary="Retrieve laundry order"),
)
class LaundryOrderViewSet(viewsets.ReadOnlyModelViewSet):

    serializer_class = LaundryOrderSerializer
    permission_classes = [IsAuthenticated]

    queryset = LaundryOrder.objects.select_related("customer", "booking", "received_by")

    def get_queryset(self):

        queryset = super().get_queryset()

        user = self.request.user

        if user.role in ASSESSMENT_ROLES:
            return queryset

        if user.role == CustomUser.UserRole.CUSTOMER:
            return queryset.filter(customer=user)

        return queryset.none()


@extend_schema(
    tags=["Laundry Assessment"],
    summary="Create clothing assessment",
    request=CreateAssessmentSerializer,
    responses={201: AssessmentDetailSerializer},
)
class CreateAssessmentView(APIView):

    permission_classes = [CanAssessLaundry]

    def post(self, request, order_id):

        serializer = CreateAssessmentSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        assessment = create_assessment(
            order_id=order_id,
            assessed_by=request.user,
            items=serializer.validated_data["items"],
            assessment_notes=serializer.validated_data.get("assessment_notes", ""),
        )

        return Response(
            AssessmentDetailSerializer(assessment).data, status=status.HTTP_201_CREATED
        )


@extend_schema(
    tags=["Laundry Assessment"],
    summary="Submit assessment for customer approval",
    request=None,
    responses={200: AssessmentDetailSerializer},
)
class SubmitAssessmentView(APIView):

    permission_classes = [CanAssessLaundry]

    def post(self, request, assessment_id):

        assessment = submit_assessment(assessment_id=assessment_id)

        return Response(AssessmentDetailSerializer(assessment).data)


@extend_schema(
    tags=["Laundry Assessment"],
    summary="Approve laundry assessment",
    request=None,
    responses={200: AssessmentDetailSerializer},
)
class ApproveAssessmentView(APIView):

    permission_classes = [IsVerifiedCustomer]

    def post(self, request, assessment_id):

        assessment = approve_assessment(
            assessment_id=assessment_id, customer=request.user
        )

        return Response(AssessmentDetailSerializer(assessment).data)


@extend_schema(
    tags=["Laundry Assessment"],
    summary="Dispute laundry assessment",
    request=DisputeAssessmentSerializer,
    responses={201: LaundryPriceDisputeSerializer},
)
class DisputeAssessmentView(APIView):

    permission_classes = [IsVerifiedCustomer]

    def post(self, request, assessment_id):

        serializer = DisputeAssessmentSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        dispute = dispute_assessment(
            assessment_id=assessment_id,
            customer=request.user,
            reason=serializer.validated_data["reason"],
        )

        return Response(
            LaundryPriceDisputeSerializer(dispute).data, status=status.HTTP_201_CREATED
        )


@extend_schema(
    tags=["Laundry Assessment"],
    summary="Resolve customer price dispute",
    request=ResolveDisputeSerializer,
    responses={200: LaundryPriceDisputeSerializer},
)
class ResolveDisputeView(APIView):

    permission_classes = [IsLaundryManager]

    def post(self, request, dispute_id):

        serializer = ResolveDisputeSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        dispute = resolve_dispute(
            dispute_id=dispute_id,
            resolved_by=request.user,
            resolution_notes=serializer.validated_data["resolution_notes"],
        )

        return Response(LaundryPriceDisputeSerializer(dispute).data)


@extend_schema_view(
    list=extend_schema(tags=["Laundry Assessment"], summary="List laundry assessments"),
    retrieve=extend_schema(
        tags=["Laundry Assessment"], summary="Retrieve laundry assessment"
    ),
)
class LaundryAssessmentViewSet(viewsets.ReadOnlyModelViewSet):

    serializer_class = AssessmentDetailSerializer

    permission_classes = [IsAuthenticated]

    queryset = LaundryAssessment.objects.select_related(
        "order", "assessed_by"
    ).prefetch_related("items__laundry_item", "items__service")

    def get_queryset(self):

        queryset = super().get_queryset()

        user = self.request.user

        if user.role in ASSESSMENT_ROLES:
            return queryset

        if user.role == CustomUser.UserRole.CUSTOMER:
            return queryset.filter(order__customer=user).exclude(
                status=LaundryAssessment.Status.DRAFT
            )

        return queryset.none()
