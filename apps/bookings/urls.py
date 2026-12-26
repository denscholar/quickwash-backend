from django.urls import path, include

from rest_framework.routers import DefaultRouter

from .views import AvailablePickupSlotsView, PickupBookingViewSet, ServiceAreaListView

router = DefaultRouter()

router.register("pickups", PickupBookingViewSet, basename="pickup-bookings")


urlpatterns = [
    path("service-areas/", ServiceAreaListView.as_view(), name="service-areas"),
    path(
        "available-slots/", AvailablePickupSlotsView.as_view(), name="available-slots"
    ),
    path("", include(router.urls)),
]
