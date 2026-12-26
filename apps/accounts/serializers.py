from django.contrib.auth import authenticate

from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import CustomUser
from apps.accounts.utils import normalize_phone_number


class UserSerializer(serializers.ModelSerializer):

    class Meta:
        model = CustomUser

        fields = [
            "id",
            "first_name",
            "last_name",
            "email",
            "phone_number",
            "role",
            "is_phone_verified",
            "is_email_verified",
            "date_joined",
        ]

        read_only_fields = fields


class RegisterSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True, min_length=8, style={"input_type": "password"}
    )


    email = serializers.EmailField(required=False, allow_null=True, allow_blank=True)

    class Meta:
        model = CustomUser

        fields = [
            "first_name",
            "last_name",
            "phone_number",
            "email",
            "password",
        ]

    def validate_phone_number(self, value):

        phone_number = normalize_phone_number(value)

        if CustomUser.objects.filter(phone_number=phone_number).exists():
            raise serializers.ValidationError(
                "An account with this phone number already exists."
            )

        return phone_number

    def validate_email(self, value):

        if not value:
            return None

        email = value.strip().lower()

        if CustomUser.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
            )

        return email


    def create(self, validated_data):

        validated_data["role"] = CustomUser.UserRole.CUSTOMER

        return CustomUser.objects.create_user(**validated_data)


class VerifyOTPSerializer(serializers.Serializer):

    phone_number = serializers.CharField()

    otp = serializers.RegexField(
        regex=r"^\d{6}$",
        error_messages={"invalid": "OTP must contain exactly six digits."},
    )

    def validate_phone_number(self, value):
        return normalize_phone_number(value)


class ResendOTPSerializer(serializers.Serializer):

    phone_number = serializers.CharField()

    def validate_phone_number(self, value):
        return normalize_phone_number(value)


class LoginSerializer(serializers.Serializer):

    phone_number = serializers.CharField()

    password = serializers.CharField(write_only=True)

    def validate(self, attrs):

        phone_number = normalize_phone_number(attrs["phone_number"])

        password = attrs["password"]

        user = authenticate(
            request=self.context.get("request"),
            username=phone_number,
            password=password,
        )

        if not user:
            raise serializers.ValidationError("Invalid phone number or password.")

        if not user.is_active:
            raise serializers.ValidationError("This account is inactive.")

        if not user.is_phone_verified:
            raise serializers.ValidationError(
                "Please verify your phone number before logging in."
            )

        attrs["user"] = user

        return attrs


class LogoutSerializer(serializers.Serializer):

    refresh = serializers.CharField()
