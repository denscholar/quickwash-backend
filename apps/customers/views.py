from django.shortcuts import render
from django.db import transaction

from rest_framework import (
    viewsets,
    status,
)

from rest_framework.decorators import action
from rest_framework.response import Response

from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
)

from .models import CustomerAddress
from .serializers import CustomerAddressSerializer
from .permissions import (
    IsVerifiedCustomer,
    IsAddressOwner,
)


@extend_schema_view(
    list=extend_schema(tags=["Customer Addresses"], summary="List customer addresses"),
    retrieve=extend_schema(
        tags=["Customer Addresses"], summary="Retrieve customer address"
    ),
    create=extend_schema(
        tags=["Customer Addresses"], summary="Create customer address"
    ),
    update=extend_schema(
        tags=["Customer Addresses"], summary="Update customer address"
    ),
    partial_update=extend_schema(
        tags=["Customer Addresses"], summary="Partially update customer address"
    ),
    destroy=extend_schema(
        tags=["Customer Addresses"], summary="Delete customer address"
    ),
)
class CustomerAddressViewSet(viewsets.ModelViewSet):

    serializer_class = CustomerAddressSerializer

    permission_classes = [
        IsVerifiedCustomer,
        IsAddressOwner,
    ]

    http_method_names = [
        "get",
        "post",
        "put",
        "patch",
        "delete",
        "head",
        "options",
    ]

    def get_queryset(self):

        return CustomerAddress.objects.filter(
            customer=self.request.user, is_active=True
        )

    def perform_create(self, serializer):

        with transaction.atomic():

            customer = (
                type(self.request.user)
                .objects.select_for_update()
                .get(pk=self.request.user.pk)
            )

            has_address = CustomerAddress.objects.filter(
                customer=customer, is_active=True
            ).exists()

            serializer.save(customer=customer, is_default=not has_address)

    def perform_destroy(self, instance):

        with transaction.atomic():

            type(self.request.user).objects.select_for_update().get(
                pk=self.request.user.pk
            )

            was_default = instance.is_default

            instance.is_active = False
            instance.is_default = False

            instance.save(
                update_fields=[
                    "is_active",
                    "is_default",
                    "updated_at",
                ]
            )

            if was_default:

                replacement = (
                    CustomerAddress.objects.filter(
                        customer=self.request.user, is_active=True
                    )
                    .exclude(pk=instance.pk)
                    .order_by("-created_at")
                    .first()
                )

                if replacement:
                    replacement.is_default = True
                    replacement.save(
                        update_fields=[
                            "is_default",
                            "updated_at",
                        ]
                    )

    @extend_schema(
        tags=["Customer Addresses"],
        summary="Set default customer address",
        request=None,
        responses={200: CustomerAddressSerializer},
    )
    @action(detail=True, methods=["post"], url_path="set-default")
    def set_default(self, request, pk=None):

        with transaction.atomic():

            type(request.user).objects.select_for_update().get(pk=request.user.pk)

            address = self.get_object()

            CustomerAddress.objects.filter(
                customer=request.user, is_default=True
            ).update(is_default=False)

            address.is_default = True
            address.save(
                update_fields=[
                    "is_default",
                    "updated_at",
                ]
            )

        return Response(self.get_serializer(address).data, status=status.HTTP_200_OK)
