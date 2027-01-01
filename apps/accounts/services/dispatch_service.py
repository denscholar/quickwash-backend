import logging

from django.conf import settings

from apps.accounts.services.sms_delivery_service import (
    process_sms_outbox,
)

logger = logging.getLogger(__name__)


def dispatch_sms_outbox(outbox_id):
    """
    Dispatch SMS based on OTP_DELIVERY_MODE.

    sync:
        Process SMS immediately.

    celery:
        Queue SMS for background processing.
    """

    delivery_mode = settings.OTP_DELIVERY_MODE

    if delivery_mode == "sync":

        try:
            return process_sms_outbox(outbox_id)

        except Exception:
            logger.exception("Synchronous SMS dispatch failed: %s", outbox_id)
            return None

    if delivery_mode == "celery":

        try:
            from apps.accounts.tasks import send_sms_outbox

            send_sms_outbox.delay(str(outbox_id))

            return "queued"

        except Exception:
            logger.exception("Celery SMS dispatch failed: %s", outbox_id)
            return None

    raise ValueError(f"Unsupported OTP delivery mode: {delivery_mode}")
