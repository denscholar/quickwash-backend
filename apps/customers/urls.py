from django.urls import path, include

from rest_framework.routers import DefaultRouter

from .views import CustomerAddressViewSet

router = DefaultRouter()

router.register("addresses", CustomerAddressViewSet, basename="customer-addresses")


urlpatterns = [
    path("", include(router.urls)),
]
