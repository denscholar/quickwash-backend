import logging

from cryptography.fernet import InvalidToken

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import SMSOutbox

from apps.accounts.services.otp_service import get_cipher

from apps.accounts.services.sms_service import (
    get_sms_provider,
    SMSPermanentError,
    SMSUnknownOutcome,
)

logger = logging.getLogger(__name__)


def process_sms_outbox(outbox_id):
    """
    Process a pending SMS outbox record.

    This function can be called directly by Django
    or asynchronously by a Celery worker.
    """

    # -----------------------------------------
    # CLAIM OUTBOX RECORD
    # -----------------------------------------

    with transaction.atomic():

        outbox = (
            SMSOutbox.objects.select_for_update()
            .select_related("otp")
            .filter(pk=outbox_id)
            .first()
        )

        if not outbox:
            return None

        if outbox.status != SMSOutbox.Status.PENDING:
            return outbox.status

        if outbox.next_attempt_at and outbox.next_attempt_at > timezone.now():
            return outbox.status

        if outbox.otp.is_used or outbox.otp.expires_at <= timezone.now():
            outbox.status = SMSOutbox.Status.FAILED
            outbox.last_error = "OTP expired or invalidated."

            outbox.save(
                update_fields=[
                    "status",
                    "last_error",
                    "updated_at",
                ]
            )

            return outbox.status

        outbox.status = SMSOutbox.Status.PROCESSING
        outbox.processing_started_at = timezone.now()
        outbox.attempts += 1

        outbox.save(
            update_fields=[
                "status",
                "processing_started_at",
                "attempts",
                "updated_at",
            ]
        )

    # -----------------------------------------
    # SEND SMS OUTSIDE DATABASE TRANSACTION
    # -----------------------------------------

    try:

        message = get_cipher().decrypt(outbox.encrypted_message.encode()).decode()

        provider = get_sms_provider()

        message_id = provider.send(outbox.phone_number, message)

    except SMSPermanentError as exc:

        SMSOutbox.objects.filter(
            pk=outbox_id, status=SMSOutbox.Status.PROCESSING
        ).update(
            status=SMSOutbox.Status.FAILED,
            last_error=str(exc),
        )

        return SMSOutbox.Status.FAILED

    except (SMSUnknownOutcome, InvalidToken) as exc:

        SMSOutbox.objects.filter(
            pk=outbox_id, status=SMSOutbox.Status.PROCESSING
        ).update(
            status=SMSOutbox.Status.UNKNOWN,
            last_error=type(exc).__name__,
        )

        logger.warning("SMS outcome unknown for outbox %s", outbox_id)

        return SMSOutbox.Status.UNKNOWN

    except Exception:

        SMSOutbox.objects.filter(
            pk=outbox_id, status=SMSOutbox.Status.PROCESSING
        ).update(
            status=SMSOutbox.Status.UNKNOWN,
            last_error="Unexpected SMS delivery error",
        )

        logger.exception("Unexpected SMS delivery failure: %s", outbox_id)

        return SMSOutbox.Status.UNKNOWN

    # -----------------------------------------
    # RECORD PROVIDER ACCEPTANCE
    # -----------------------------------------

    SMSOutbox.objects.filter(pk=outbox_id, status=SMSOutbox.Status.PROCESSING).update(
        status=SMSOutbox.Status.ACCEPTED,
        provider_message_id=message_id,
        accepted_at=timezone.now(),
        last_error=None,
    )

    return SMSOutbox.Status.ACCEPTED
