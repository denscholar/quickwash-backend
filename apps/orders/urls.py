from django.urls import path, include

from rest_framework.routers import DefaultRouter

from .views import (
    ReceiveOnlineLaundryView,
    ReceiveWalkInLaundryView,
    LaundryOrderViewSet,
    LaundryAssessmentViewSet,
    CreateAssessmentView,
    SubmitAssessmentView,
    ApproveAssessmentView,
    DisputeAssessmentView,
    ResolveDisputeView,
)

router = DefaultRouter()

router.register("orders", LaundryOrderViewSet, basename="laundry-orders")

router.register("assessments", LaundryAssessmentViewSet, basename="laundry-assessments")


urlpatterns = [
    path(
        "receive/online/",
        ReceiveOnlineLaundryView.as_view(),
        name="receive-online-laundry",
    ),
    path(
        "receive/walk-in/",
        ReceiveWalkInLaundryView.as_view(),
        name="receive-walk-in-laundry",
    ),
    path(
        "orders/<uuid:order_id>/assess/",
        CreateAssessmentView.as_view(),
        name="create-assessment",
    ),
    path(
        "assessments/<uuid:assessment_id>/submit/",
        SubmitAssessmentView.as_view(),
        name="submit-assessment",
    ),
    path(
        "assessments/<uuid:assessment_id>/approve/",
        ApproveAssessmentView.as_view(),
        name="approve-assessment",
    ),
    path(
        "assessments/<uuid:assessment_id>/dispute/",
        DisputeAssessmentView.as_view(),
        name="dispute-assessment",
    ),
    path(
        "disputes/<uuid:dispute_id>/resolve/",
        ResolveDisputeView.as_view(),
        name="resolve-dispute",
    ),
    path("", include(router.urls)),
]
