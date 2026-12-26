import phonenumbers

from rest_framework.exceptions import ValidationError


def normalize_phone_number(phone_number):
    """
    Normalize a phone number into E.164 format.

    Examples:
        08031234567 -> +2348031234567
        2348031234567 -> +2348031234567
        +2348031234567 -> +2348031234567
    """

    if not phone_number:
        raise ValidationError({"phone_number": "Phone number is required."})

    phone_number = str(phone_number).strip()

    try:
        if phone_number.startswith("234") and not phone_number.startswith("+"):
            phone_number = f"+{phone_number}"

        parsed_number = phonenumbers.parse(phone_number, "NG")

        if not phonenumbers.is_valid_number(parsed_number):
            raise ValidationError({"phone_number": "Enter a valid phone number."})

        return phonenumbers.format_number(
            parsed_number, phonenumbers.PhoneNumberFormat.E164
        )

    except phonenumbers.NumberParseException:
        raise ValidationError({"phone_number": "Invalid phone number format."})
