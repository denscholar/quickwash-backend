from django.urls import path, include

from rest_framework.routers import DefaultRouter

from .views import (
    AvailableRidersView,
    AssignRiderView,
    PickupAssignmentViewSet,
)

router = DefaultRouter()

router.register("assignments", PickupAssignmentViewSet, basename="pickup-assignments")


urlpatterns = [
    path("riders/available/", AvailableRidersView.as_view(), name="available-riders"),
    path("assignments/assign/", AssignRiderView.as_view(), name="assign-rider"),
    path("", include(router.urls)),
]
