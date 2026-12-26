import hmac
import secrets
from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac
from rest_framework.exceptions import ValidationError
from apps.accounts.models import PhoneOTP, CustomUser, SMSOutbox
from cryptography.fernet import Fernet


def get_cipher():
    return Fernet(settings.OTP_ENCRYPTION_KEY.encode())


def hash_otp(user_id, otp):
    return salted_hmac(
        "quickwash.phone_verification", f"{user_id}:{otp}", secret=settings.SECRET_KEY
    ).hexdigest()


def issue_phone_otp(user_id):
    """
    Must be called inside a database transaction.

    Locks the user, validates resend limits,
    invalidates previous OTPs, and creates
    the new OTP and SMS outbox record.
    """
    user = CustomUser.objects.select_for_update().get(pk=user_id)

    now = timezone.now()

    recent_otp = (
        PhoneOTP.objects.filter(user=user, purpose=PhoneOTP.Purpose.PHONE_VERIFICATION)
        .order_by("-created_at")
        .first()
    )

    if recent_otp:
        cooldown_end = recent_otp.created_at + timedelta(
            seconds=settings.OTP_RESEND_COOLDOWN_SECONDS
        )

        if now < cooldown_end:
            raise ValidationError("Please wait before requesting another OTP.")

    hourly_count = PhoneOTP.objects.filter(
        user=user, created_at__gte=now - timedelta(hours=1)
    ).count()

    if hourly_count >= settings.OTP_MAX_REQUESTS_PER_HOUR:
        raise ValidationError("OTP request limit exceeded.")

    PhoneOTP.objects.filter(
        user=user, purpose=PhoneOTP.Purpose.PHONE_VERIFICATION, is_used=False
    ).update(is_used=True)

    # Invalidate unsent messages containing old OTPs.

    SMSOutbox.objects.filter(user=user, status=SMSOutbox.Status.PENDING).update(
        status=SMSOutbox.Status.FAILED
    )

    otp_code = f"{secrets.randbelow(1000000):06d}"

    otp_record = PhoneOTP.objects.create(
        user=user,
        purpose=PhoneOTP.Purpose.PHONE_VERIFICATION,
        otp_hash=hash_otp(user.id, otp_code),
        expires_at=now + timedelta(seconds=settings.OTP_EXPIRY_SECONDS),
    )

    message = (
        f"Your QuickWash verification code is "
        f"{otp_code}. It expires in 5 minutes. "
        f"Do not share this code."
    )

    encrypted_message = get_cipher().encrypt(message.encode()).decode()

    outbox = SMSOutbox.objects.create(
        user=user,
        otp=otp_record,
        phone_number=user.phone_number,
        encrypted_message=encrypted_message,
        status=SMSOutbox.Status.PENDING,
        next_attempt_at=now,
    )

    return outbox


def verify_phone_otp(user_id, otp_code):
    """
    Verify OTP safely under a database lock.
    """

    error = None
    verified = False

    with transaction.atomic():

        user = CustomUser.objects.select_for_update().get(pk=user_id)

        otp_record = (
            PhoneOTP.objects.select_for_update()
            .filter(
                user=user, purpose=PhoneOTP.Purpose.PHONE_VERIFICATION, is_used=False
            )
            .order_by("-created_at")
            .first()
        )

        if user.is_phone_verified:
            error = "Phone number is already verified."

        elif not otp_record:
            error = "Invalid verification code."

        elif timezone.now() >= otp_record.expires_at:
            otp_record.is_used = True
            otp_record.save(update_fields=["is_used"])
            error = "Verification code has expired."

        elif otp_record.attempts >= settings.OTP_MAX_ATTEMPTS:
            otp_record.is_used = True
            otp_record.save(update_fields=["is_used"])
            error = "Maximum verification attempts exceeded."

        else:
            expected_hash = hash_otp(user.id, otp_code)

            if not hmac.compare_digest(otp_record.otp_hash, expected_hash):
                otp_record.attempts += 1

                if otp_record.attempts >= settings.OTP_MAX_ATTEMPTS:
                    otp_record.is_used = True

                otp_record.save(update_fields=["attempts", "is_used"])

                error = "Invalid verification code."

            else:
                otp_record.is_used = True
                otp_record.save(update_fields=["is_used"])

                user.is_phone_verified = True
                user.save(update_fields=["is_phone_verified"])

                SMSOutbox.objects.filter(
                    user=user, status=SMSOutbox.Status.PENDING
                ).update(status=SMSOutbox.Status.FAILED)

                verified = True

    if error:
        raise ValidationError({"otp": error})

    return verified


# def generate_phone_otp(user):
#     """
#     Generate and persist a new phone verification OTP.

#     Returns the plaintext OTP for delivery.
#     Never expose it in an API response.
#     """

#     otp = f"{secrets.randbelow(1000000):06d}"

#     with transaction.atomic():

#         PhoneOTP.objects.filter(
#             user=user, purpose=PhoneOTP.Purpose.PHONE_VERIFICATION, is_used=False
#         ).update(is_used=True)

#         PhoneOTP.objects.create(
#             user=user,
#             purpose=PhoneOTP.Purpose.PHONE_VERIFICATION,
#             otp_hash=hash_otp(user.id, otp),
#             expires_at=timezone.now() + timedelta(minutes=OTP_EXPIRY_MINUTES),
#         )

#     return otp


# def verify_phone_otp(user, otp):
#     """
#     Verify a customer's phone OTP.

#     Returns True after successful verification.
#     """

#     error_message = None
#     verified = False

#     with transaction.atomic():

#         locked_user = CustomUser.objects.select_for_update().get(pk=user.pk)

#         otp_record = (
#             PhoneOTP.objects.select_for_update()
#             .filter(
#                 user=locked_user,
#                 purpose=PhoneOTP.Purpose.PHONE_VERIFICATION,
#                 is_used=False,
#             )
#             .order_by("-created_at")
#             .first()
#         )

#         if not otp_record:
#             error_message = "No active verification code found."

#         elif otp_record.is_expired:
#             otp_record.is_used = True
#             otp_record.save(update_fields=["is_used"])
#             error_message = "Verification code has expired."

#         elif otp_record.attempts >= MAX_OTP_ATTEMPTS:
#             otp_record.is_used = True
#             otp_record.save(update_fields=["is_used"])
#             error_message = "Maximum verification attempts exceeded."

#         else:
#             expected_hash = hash_otp(locked_user.id, str(otp))

#             if not hmac.compare_digest(otp_record.otp_hash, expected_hash):
#                 otp_record.attempts += 1

#                 if otp_record.attempts >= MAX_OTP_ATTEMPTS:
#                     otp_record.is_used = True

#                 otp_record.save(update_fields=["attempts", "is_used"])

#                 error_message = "Invalid verification code."

#             else:
#                 otp_record.is_used = True
#                 otp_record.save(update_fields=["is_used"])

#                 locked_user.is_phone_verified = True
#                 locked_user.save(update_fields=["is_phone_verified"])

#                 verified = True

#     if error_message:
#         raise ValidationError({"otp": error_message})

#     return verified
