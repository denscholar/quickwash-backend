import logging

from apps.accounts.tasks import send_sms_outbox

logger = logging.getLogger(__name__)


def dispatch_sms_outbox(outbox_id):
    """
    Best-effort immediate dispatch.

    If Redis is unavailable, the database outbox
    remains available for scheduled recovery.
    """

    try:
        send_sms_outbox.delay(str(outbox_id))

    except Exception:
        logger.exception("Could not enqueue SMS outbox %s", outbox_id)
