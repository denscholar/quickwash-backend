import os

from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = "Create the initial QuickWash superuser."

    def handle(self, *args, **options):

        User = get_user_model()

        phone_number = os.getenv("DJANGO_SUPERUSER_PHONE")
        password = os.getenv("DJANGO_SUPERUSER_PASSWORD")

        if not phone_number or not password:
            raise CommandError("Superuser environment variables are missing.")

        if User.objects.filter(phone_number=phone_number).exists():
            self.stdout.write("Superuser account already exists.")
            return

        User.objects.create_superuser(
            phone_number=phone_number,
            password=password,
        )

        self.stdout.write(
            self.style.SUCCESS("QuickWash superuser created successfully.")
        )
