from django.urls import path, include

from rest_framework.routers import DefaultRouter

from .views import (
    LaundryCategoryViewSet,
    LaundryItemViewSet,
    LaundryServiceViewSet,
    ServicePriceViewSet,
)

router = DefaultRouter()

router.register("categories", LaundryCategoryViewSet, basename="laundry-categories")

router.register("items", LaundryItemViewSet, basename="laundry-items")

router.register("services", LaundryServiceViewSet, basename="laundry-services")

router.register("prices", ServicePriceViewSet, basename="laundry-prices")


urlpatterns = [
    path("", include(router.urls)),
]
