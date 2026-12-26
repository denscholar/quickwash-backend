from rest_framework import serializers

from apps.accounts.utils import normalize_phone_number
from apps.bookings.models import ServiceArea

from .models import CustomerAddress


class CustomerAddressSerializer(serializers.ModelSerializer):
    service_area = serializers.PrimaryKeyRelatedField(
        queryset=ServiceArea.objects.filter(is_active=True), required=True
    )

    phone_number = serializers.CharField()

    class Meta:
        model = CustomerAddress

        fields = [
            "id",
            "label",
            "recipient_name",
            "phone_number",
            "street_address",
            "apartment",
            "landmark",
            "city",
            "state",
            "country",
            "service_area",
            "is_default",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "is_default",
            "is_active",
            "created_at",
            "updated_at",
        ]

    def validate_phone_number(self, value):
        return normalize_phone_number(value)

    def validate(self, attrs):

        required_fields = [
            "recipient_name",
            "street_address",
            "city",
            "state",
        ]

        for field in required_fields:

            value = attrs.get(field)

            if value is not None and not value.strip():
                raise serializers.ValidationError(
                    {field: "This field cannot be empty."}
                )

        return attrs

    def validate(self, attrs):

        attrs = super().validate(attrs)

        service_area = attrs.get(
            "service_area", getattr(self.instance, "service_area", None)
        )

        if service_area:

            city = attrs.get("city", getattr(self.instance, "city", None))

            state = attrs.get("state", getattr(self.instance, "state", None))

            if (
                city
                and state
                and (
                    city.strip().casefold() != service_area.city.casefold()
                    or state.strip().casefold() != service_area.state.casefold()
                )
            ):
                raise serializers.ValidationError(
                    {
                        "service_area": (
                            "Selected service area does not match "
                            "the address city and state."
                        )
                    }
                )

        return attrs
