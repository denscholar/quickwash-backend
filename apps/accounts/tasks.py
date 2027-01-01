import logging

from datetime import timedelta

from celery import shared_task

from django.db import transaction
from django.utils import timezone

from cryptography.fernet import InvalidToken

from apps.accounts.models import SMSOutbox
from apps.accounts.services.otp_service import get_cipher
from apps.accounts.services.sms_delivery_service import process_sms_outbox
from apps.accounts.services.sms_service import (
    TermiiSMSProvider,
    SMSPermanentError,
    SMSUnknownOutcome,
)

logger = logging.getLogger(__name__)


@shared_task(ignore_result=True)
def send_sms_outbox(outbox_id):
    return process_sms_outbox(outbox_id)


# @shared_task(ignore_result=True)
# def send_sms_outbox(outbox_id):

#     with transaction.atomic():

#         outbox = (
#             SMSOutbox.objects.select_for_update()
#             .select_related("otp")
#             .filter(pk=outbox_id)
#             .first()
#         )

#         if not outbox:
#             return

#         if outbox.status != SMSOutbox.Status.PENDING:
#             return

#         if outbox.next_attempt_at and outbox.next_attempt_at > timezone.now():
#             return

#         if outbox.otp.is_used or outbox.otp.expires_at <= timezone.now():
#             outbox.status = SMSOutbox.Status.FAILED
#             outbox.last_error = "OTP expired or invalidated."
#             outbox.save()
#             return

#         outbox.status = SMSOutbox.Status.PROCESSING
#         outbox.processing_started_at = timezone.now()
#         outbox.attempts += 1
#         outbox.save()

#     # External HTTP request happens outside the transaction.
#     try:
#         message = get_cipher().decrypt(outbox.encrypted_message.encode()).decode()

#         provider = TermiiSMSProvider()

#         message_id = provider.send(outbox.phone_number, message)

#     except SMSPermanentError as exc:

#         SMSOutbox.objects.filter(
#             pk=outbox_id, status=SMSOutbox.Status.PROCESSING
#         ).update(status=SMSOutbox.Status.FAILED, last_error=str(exc))

#         return

#     except (SMSUnknownOutcome, InvalidToken) as exc:

#         SMSOutbox.objects.filter(
#             pk=outbox_id, status=SMSOutbox.Status.PROCESSING
#         ).update(status=SMSOutbox.Status.UNKNOWN, last_error=type(exc).__name__)

#         logger.warning("SMS outcome requires investigation: %s", outbox_id)

#         return

#     except Exception:

#         SMSOutbox.objects.filter(
#             pk=outbox_id, status=SMSOutbox.Status.PROCESSING
#         ).update(
#             status=SMSOutbox.Status.UNKNOWN, last_error="Unexpected delivery error"
#         )

#         logger.exception("Unexpected SMS processing error: %s", outbox_id)

#         return

#     SMSOutbox.objects.filter(pk=outbox_id, status=SMSOutbox.Status.PROCESSING).update(
#         status=SMSOutbox.Status.ACCEPTED,
#         provider_message_id=message_id,
#         accepted_at=timezone.now(),
#         last_error=None,
#     )


@shared_task(ignore_result=True)
def recover_pending_sms():

    now = timezone.now()

    pending_ids = list(
        SMSOutbox.objects.filter(
            status=SMSOutbox.Status.PENDING,
            next_attempt_at__lte=now,
            otp__expires_at__gt=now,
            otp__is_used=False,
        )
        .order_by("created_at")
        .values_list("id", flat=True)[:100]
    )

    from apps.accounts.services.dispatch_service import dispatch_sms_outbox

    for outbox_id in pending_ids:
        dispatch_sms_outbox(outbox_id)


@shared_task(ignore_result=True)
def recover_interrupted_sms():

    cutoff = timezone.now() - timedelta(minutes=2)

    updated = SMSOutbox.objects.filter(
        status=SMSOutbox.Status.PROCESSING, processing_started_at__lt=cutoff
    ).update(
        status=SMSOutbox.Status.UNKNOWN,
        last_error=("Worker interrupted; provider outcome unknown."),
    )

    if updated:
        logger.warning("%s interrupted SMS deliveries require reconciliation.", updated)
