from rest_framework import status, serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.exceptions import ValidationError
from rest_framework.throttling import ScopedRateThrottle
from django.db import transaction, IntegrityError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from drf_spectacular.utils import (
    extend_schema,
    OpenApiExample,
    OpenApiResponse,
    inline_serializer,
)

from apps.accounts.models import CustomUser

from apps.accounts.serializers import (
    RegisterSerializer,
    VerifyOTPSerializer,
    ResendOTPSerializer,
    LoginSerializer,
    LogoutSerializer,
    UserSerializer,
)

from apps.accounts.services.dispatch_service import dispatch_sms_outbox
from apps.accounts.services.otp_service import (
    # generate_phone_otp,
    issue_phone_otp,
    verify_phone_otp,
)

import logging

logger = logging.getLogger(__name__)

# from apps.accounts.services.sms_service import send_otp_sms

# ============================================================
# REGISTRATION
# ============================================================


class RegisterView(APIView):

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "registration"

    @extend_schema(
        tags=["Authentication"],
        summary="Register a new customer",
        description=(
            "Register a new QuickWash customer using their phone number. "
            "Email is optional. The phone number is normalized to E.164 format. "
            "After registration, a six-digit OTP is generated and sent "
            "to the customer's phone number for verification. "
            "Public registration always creates a customer account."
        ),
        request=RegisterSerializer,
        responses={
            201: OpenApiResponse(
                response=inline_serializer(
                    name="RegistrationSuccessResponse",
                    fields={
                        "message": serializers.CharField(),
                        "user": UserSerializer(),
                    },
                ),
                description="Customer registered successfully.",
            ),
            400: OpenApiResponse(description="Invalid registration details."),
            429: OpenApiResponse(description="Registration rate limit exceeded."),
        },
        examples=[
            OpenApiExample(
                "Registration Request",
                value={
                    "first_name": "Dennis",
                    "last_name": "Akagha",
                    "phone_number": "08031234567",
                    "email": "dennis@example.com",
                    "password": "SecurePassword123!",
                },
                request_only=True,
            ),
            OpenApiExample(
                "Registration Success",
                value={
                    "message": (
                        "Registration successful. " "Please verify your phone number."
                    ),
                    "user": {
                        "id": "550e8400-e29b-41d4-a716-446655440000",
                        "first_name": "Dennis",
                        "last_name": "Akagha",
                        "email": "dennis@example.com",
                        "phone_number": "+2348031234567",
                        "role": "customer",
                        "is_phone_verified": False,
                        "is_email_verified": False,
                        "date_joined": "2026-12-24T10:00:00Z",
                    },
                },
                response_only=True,
                status_codes=["201"],
            ),
        ],
        auth=[],
    )
    def post(self, request):

        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():

                user = serializer.save()

                logger.info("QuickWash registration: user created.")

                outbox = issue_phone_otp(user.id)

                logger.info("QuickWash registration: OTP outbox created.")

                transaction.on_commit(
                    lambda outbox_id=str(outbox.id): dispatch_sms_outbox(outbox_id)
                )

        except IntegrityError:
            logger.exception("QuickWash registration database integrity error.")
            
            raise ValidationError({"detail": "Unable to register with these details."})

        return Response(
            {
                "message": (
                    "Account created. Your verification " "code is being sent."
                ),
                "user": UserSerializer(user).data,
                "verification_required": True,
                "otp_expires_in_seconds": 300,
            },
            status=status.HTTP_201_CREATED,
        )


# ============================================================
# VERIFY PHONE OTP
# ============================================================


class VerifyOTPView(APIView):

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp"

    @extend_schema(
        tags=["Authentication"],
        summary="Verify customer phone number",
        description=(
            "Verify a customer's phone number using the six-digit OTP "
            "sent during registration. The OTP expires after five minutes "
            "and can only be used once. Successful verification updates "
            "the user's is_phone_verified field to True."
        ),
        request=VerifyOTPSerializer,
        responses={
            200: OpenApiResponse(
                response=inline_serializer(
                    name="OTPVerificationSuccessResponse",
                    fields={
                        "message": serializers.CharField(),
                    },
                ),
                description="Phone number verified successfully.",
            ),
            400: OpenApiResponse(
                description=("Invalid, expired, or previously used OTP.")
            ),
            429: OpenApiResponse(description="OTP verification rate limit exceeded."),
        },
        examples=[
            OpenApiExample(
                "Verify OTP Request",
                value={
                    "phone_number": "08031234567",
                    "otp": "123456",
                },
                request_only=True,
            ),
            OpenApiExample(
                "Verification Success",
                value={"message": "Phone number verified successfully."},
                response_only=True,
                status_codes=["200"],
            ),
        ],
        auth=[],
    )
    def post(self, request):

        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        phone_number = serializer.validated_data["phone_number"]
        otp = serializer.validated_data["otp"]

        try:
            user = CustomUser.objects.get(phone_number=phone_number)

        except CustomUser.DoesNotExist:
            return Response(
                {"message": "Invalid verification request."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        verify_phone_otp(user.id, otp)

        return Response(
            {"message": "Phone number verified successfully."},
            status=status.HTTP_200_OK,
        )


# ============================================================
# RESEND PHONE OTP
# ============================================================


class ResendOTPView(APIView):

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp"

    @extend_schema(
        tags=["Authentication"],
        summary="Resend phone verification OTP",
        description=(
            "Request another verification OTP for an existing, "
            "active customer account whose phone number has not "
            "been verified. A generic response is returned to "
            "reduce account enumeration risks."
        ),
        request=ResendOTPSerializer,
        responses={
            200: OpenApiResponse(
                response=inline_serializer(
                    name="OTPResendSuccessResponse",
                    fields={
                        "message": serializers.CharField(),
                    },
                ),
                description="OTP resend request processed.",
            ),
            400: OpenApiResponse(description="Invalid phone number."),
            429: OpenApiResponse(description="OTP request rate limit exceeded."),
        },
        examples=[
            OpenApiExample(
                "Resend OTP Request",
                value={"phone_number": "08031234567"},
                request_only=True,
            ),
            OpenApiExample(
                "Resend OTP Response",
                value={
                    "message": (
                        "If your phone number is eligible, "
                        "a verification code has been sent."
                    )
                },
                response_only=True,
                status_codes=["200"],
            ),
        ],
        auth=[],
    )
    def post(self, request):

        serializer = ResendOTPSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        phone_number = serializer.validated_data["phone_number"]

        user = CustomUser.objects.filter(
            phone_number=phone_number, is_phone_verified=False, is_active=True
        ).first()

        if user:

            try:
                with transaction.atomic():

                    outbox = issue_phone_otp(user.id)

                    transaction.on_commit(
                        lambda outbox_id=str(outbox.id): dispatch_sms_outbox(outbox_id)
                    )

            except ValidationError:
                # Preserve a generic response to avoid
                # exposing account verification state.
                pass

        return Response(
            {
                "message": (
                    "If your phone number is eligible, "
                    "a verification code will be sent."
                )
            },
            status=status.HTTP_200_OK,
        )


# ============================================================
# LOGIN
# ============================================================


class LoginView(APIView):

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    @extend_schema(
        tags=["Authentication"],
        summary="Login with phone number and password",
        description=(
            "Authenticate a QuickWash user using their registered "
            "phone number and password. The phone number is normalized "
            "before authentication. Successful authentication returns "
            "JWT access and refresh tokens together with the user's profile. "
            "The phone number must be verified before login."
        ),
        request=LoginSerializer,
        responses={
            200: OpenApiResponse(
                response=inline_serializer(
                    name="LoginSuccessResponse",
                    fields={
                        "message": serializers.CharField(),
                        "access": serializers.CharField(),
                        "refresh": serializers.CharField(),
                        "user": UserSerializer(),
                    },
                ),
                description="Login successful.",
            ),
            400: OpenApiResponse(
                description="Invalid login credentials or unverified account."
            ),
            429: OpenApiResponse(description="Login rate limit exceeded."),
        },
        examples=[
            OpenApiExample(
                "Login Request",
                value={
                    "phone_number": "08031234567",
                    "password": "SecurePassword123!",
                },
                request_only=True,
            ),
            OpenApiExample(
                "Login Success",
                value={
                    "message": "Login successful.",
                    "access": "<jwt-access-token>",
                    "refresh": "<jwt-refresh-token>",
                    "user": {
                        "id": "550e8400-e29b-41d4-a716-446655440000",
                        "first_name": "Dennis",
                        "last_name": "Akagha",
                        "email": "dennis@example.com",
                        "phone_number": "+2348031234567",
                        "role": "customer",
                        "is_phone_verified": True,
                        "is_email_verified": False,
                        "date_joined": "2026-12-24T10:00:00Z",
                    },
                },
                response_only=True,
                status_codes=["200"],
            ),
        ],
        auth=[],
    )
    def post(self, request):

        serializer = LoginSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)


        user = serializer.validated_data["user"]

        refresh = RefreshToken.for_user(user)

        return Response(
            {
                "message": "Login successful.",
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


# ============================================================
# LOGOUT
# ============================================================


class LogoutView(APIView):

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Authentication"],
        summary="Logout authenticated user",
        description=(
            "Logout an authenticated QuickWash user by blacklisting "
            "their JWT refresh token. The access token must be supplied "
            "in the Authorization header, and the refresh token must "
            "be supplied in the request body. "
            "Blacklisting the refresh token prevents its reuse but "
            "does not immediately invalidate an existing access token."
        ),
        request=LogoutSerializer,
        responses={
            200: OpenApiResponse(
                response=inline_serializer(
                    name="LogoutSuccessResponse",
                    fields={
                        "message": serializers.CharField(),
                    },
                ),
                description="Logout successful.",
            ),
            400: OpenApiResponse(description="Invalid or expired refresh token."),
            401: OpenApiResponse(
                description="Authentication credentials were not provided."
            ),
        },
        examples=[
            OpenApiExample(
                "Logout Request",
                value={"refresh": "<jwt-refresh-token>"},
                request_only=True,
            ),
            OpenApiExample(
                "Logout Success",
                value={"message": "Logout successful."},
                response_only=True,
                status_codes=["200"],
            ),
        ],
    )
    def post(self, request):

        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            refresh = RefreshToken(serializer.validated_data["refresh"])

            if str(refresh["user_id"]) != str(request.user.pk):
                return Response(
                    {"message": "Invalid refresh token."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            refresh.blacklist()

        except TokenError:
            return Response(
                {"message": "Invalid or expired refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {"message": "Logout successful."},
            status=status.HTTP_200_OK,
        )


# ============================================================
# AUTHENTICATED USER PROFILE
# ============================================================


class ProfileView(APIView):

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Authentication"],
        summary="Retrieve authenticated user profile",
        description=(
            "Retrieve the profile of the currently authenticated "
            "QuickWash user. Requires a valid JWT access token "
            "in the Authorization header."
        ),
        responses={
            200: OpenApiResponse(
                response=UserSerializer,
                description="User profile retrieved successfully.",
            ),
            401: OpenApiResponse(
                description="Authentication credentials are missing or invalid."
            ),
        },
        examples=[
            OpenApiExample(
                "Profile Response",
                value={
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "first_name": "Dennis",
                    "last_name": "Akagha",
                    "email": None,
                    "phone_number": "+2348031234567",
                    "role": "customer",
                    "is_phone_verified": True,
                    "is_email_verified": False,
                    "date_joined": "2026-12-24T10:00:00Z",
                },
                response_only=True,
                status_codes=["200"],
            ),
        ],
    )
    def get(self, request):

        serializer = UserSerializer(request.user)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )
