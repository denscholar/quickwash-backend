import logging
from django.conf import settings

logger = logging.getLogger(__name__)


import requests

from django.conf import settings


# class SMSProviderError(Exception):
#     pass


# class SMSPermanentError(SMSProviderError):
#     pass


# class SMSUnknownOutcome(SMSProviderError):
#     pass


# class TermiiSMSProvider:

#     def send(self, phone_number, message):

#         url = settings.TERMII_BASE_URL.rstrip("/") + "/api/sms/send"

#         payload = {
#             "api_key": settings.TERMII_API_KEY,
#             "to": phone_number.lstrip("+"),
#             "from": settings.TERMII_SENDER_ID,
#             "sms": message,
#             "type": "plain",
#             "channel": settings.TERMII_CHANNEL,
#         }

#         try:
#             response = requests.post(url, json=payload, timeout=(5, 10))

#         except requests.exceptions.RequestException as exc:
#             # The provider may have received the request.
#             raise SMSUnknownOutcome("SMS provider request outcome is unknown.") from exc

#         if response.status_code >= 500:
#             raise SMSUnknownOutcome("SMS provider returned a server error.")

#         if response.status_code >= 400:
#             raise SMSPermanentError(
#                 f"SMS provider rejected request: " f"HTTP {response.status_code}"
#             )

#         try:
#             data = response.json()
#         except ValueError as exc:
#             raise SMSUnknownOutcome(
#                 "SMS provider returned an invalid response."
#             ) from exc

#         message_id = data.get("message_id")

#         if not message_id:
#             raise SMSUnknownOutcome("SMS provider acceptance could not be confirmed.")

#         return str(message_id)





class SMSProviderError(Exception):
    """Base exception for SMS provider errors."""


class SMSPermanentError(SMSProviderError):
    """The provider explicitly rejected the request."""


class SMSUnknownOutcome(SMSProviderError):
    """The provider may have accepted the request."""


class TermiiSMSProvider:

    def send(self, phone_number, message):

        url = settings.TERMII_BASE_URL.rstrip("/") + "/api/sms/send"

        payload = {
            "api_key": settings.TERMII_API_KEY,
            "to": phone_number.lstrip("+"),
            "from": settings.TERMII_SENDER_ID,
            "sms": message,
            "type": "plain",
            "channel": settings.TERMII_CHANNEL,
        }

        try:
            response = requests.post(url, json=payload, timeout=(3, 7))

        except requests.exceptions.RequestException as exc:
            raise SMSUnknownOutcome("SMS provider request outcome is unknown.") from exc

        if response.status_code >= 500:
            raise SMSUnknownOutcome("SMS provider returned a server error.")

        if response.status_code >= 400:
            raise SMSPermanentError(
                f"SMS provider rejected the request: " f"HTTP {response.status_code}"
            )

        try:
            data = response.json()

        except ValueError as exc:
            raise SMSUnknownOutcome("Invalid SMS provider response.") from exc

        message_id = data.get("message_id")

        if not message_id:
            raise SMSUnknownOutcome("SMS acceptance could not be confirmed.")

        return str(message_id)


def get_sms_provider():

    provider_name = settings.SMS_PROVIDER

    if provider_name == "termii":
        return TermiiSMSProvider()

    raise ValueError(f"Unsupported SMS provider: {provider_name}")
