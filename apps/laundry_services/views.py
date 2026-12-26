from django.shortcuts import render
from rest_framework import viewsets

from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
)

from .models import (
    LaundryCategory,
    LaundryItem,
    LaundryService,
    ServicePrice,
)

from .serializers import (
    LaundryCategorySerializer,
    LaundryItemSerializer,
    LaundryServiceSerializer,
    ServicePriceSerializer,
)

from .permissions import CanManageLaundryCatalogue


class ActiveCatalogueMixin:

    permission_classes = [CanManageLaundryCatalogue]

    def get_queryset(self):

        queryset = super().get_queryset()

        user = self.request.user

        management_roles = [
            user.UserRole.LAUNDRY_MANAGER,
            user.UserRole.ADMIN,
            user.UserRole.SUPER_ADMIN,
        ]

        if user.role in management_roles:
            return queryset

        return queryset.filter(is_active=True)


@extend_schema_view(
    list=extend_schema(tags=["Laundry Categories"], summary="List laundry categories"),
    retrieve=extend_schema(
        tags=["Laundry Categories"], summary="Retrieve laundry category"
    ),
    create=extend_schema(
        tags=["Laundry Categories"], summary="Create laundry category"
    ),
    update=extend_schema(
        tags=["Laundry Categories"], summary="Update laundry category"
    ),
    partial_update=extend_schema(
        tags=["Laundry Categories"], summary="Partially update laundry category"
    ),
    destroy=extend_schema(
        tags=["Laundry Categories"], summary="Delete laundry category"
    ),
)
class LaundryCategoryViewSet(ActiveCatalogueMixin, viewsets.ModelViewSet):

    queryset = LaundryCategory.objects.all()

    serializer_class = LaundryCategorySerializer


@extend_schema_view(
    list=extend_schema(tags=["Laundry Items"], summary="List laundry items"),
    retrieve=extend_schema(tags=["Laundry Items"], summary="Retrieve laundry item"),
    create=extend_schema(tags=["Laundry Items"], summary="Create laundry item"),
    update=extend_schema(tags=["Laundry Items"], summary="Update laundry item"),
    partial_update=extend_schema(
        tags=["Laundry Items"], summary="Partially update laundry item"
    ),
    destroy=extend_schema(tags=["Laundry Items"], summary="Delete laundry item"),
)
class LaundryItemViewSet(ActiveCatalogueMixin, viewsets.ModelViewSet):

    queryset = LaundryItem.objects.select_related("category")

    serializer_class = LaundryItemSerializer


@extend_schema_view(
    list=extend_schema(tags=["Laundry Services"], summary="List laundry services"),
    retrieve=extend_schema(
        tags=["Laundry Services"], summary="Retrieve laundry service"
    ),
    create=extend_schema(tags=["Laundry Services"], summary="Create laundry service"),
    update=extend_schema(tags=["Laundry Services"], summary="Update laundry service"),
    partial_update=extend_schema(
        tags=["Laundry Services"], summary="Partially update laundry service"
    ),
    destroy=extend_schema(tags=["Laundry Services"], summary="Delete laundry service"),
)
class LaundryServiceViewSet(ActiveCatalogueMixin, viewsets.ModelViewSet):

    queryset = LaundryService.objects.all()

    serializer_class = LaundryServiceSerializer


@extend_schema_view(
    list=extend_schema(tags=["Laundry Pricing"], summary="List laundry service prices"),
    retrieve=extend_schema(
        tags=["Laundry Pricing"], summary="Retrieve laundry service price"
    ),
    create=extend_schema(
        tags=["Laundry Pricing"], summary="Create laundry service price"
    ),
    update=extend_schema(
        tags=["Laundry Pricing"], summary="Update laundry service price"
    ),
    partial_update=extend_schema(
        tags=["Laundry Pricing"], summary="Partially update laundry service price"
    ),
    destroy=extend_schema(
        tags=["Laundry Pricing"], summary="Delete laundry service price"
    ),
)
class ServicePriceViewSet(ActiveCatalogueMixin, viewsets.ModelViewSet):

    queryset = ServicePrice.objects.select_related("item", "service")

    serializer_class = ServicePriceSerializer
