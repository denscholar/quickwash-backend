from django.contrib.auth.base_user import BaseUserManager


class MyUserManager(BaseUserManager):
    """
    Custom manager for QuickWash users.

    Supports:
    - Customer creation
    - Rider creation
    - Laundry staff creation
    - Manager creation
    - Administrator creation
    - Superuser creation
    """

    def create_user(self, phone_number, password=None, email=None, **extra_fields):
        if not phone_number:
            raise ValueError("Phone number is required.")

        if not password:
            raise ValueError("Password is required.")

        phone_number = phone_number.strip()

        if not phone_number:
            raise ValueError("Phone number is required.")

        if email:
            email = self.normalize_email(email.strip()).lower()
        else:
            email = None

        if extra_fields.get("is_superuser", False):
            raise ValueError("Use create_superuser() to create superusers.")

        user = self.model(phone_number=phone_number, email=email, **extra_fields)

        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(self, phone_number, password, email=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("role", "super_admin")

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")

        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        if extra_fields.get("is_active") is not True:
            raise ValueError("Superuser must have is_active=True.")

        if extra_fields.get("role") != "super_admin":
            raise ValueError("Superuser must have the super_admin role.")

        if not phone_number or not phone_number.strip():
            raise ValueError("Phone number is required.")

        if not password:
            raise ValueError("Password is required.")

        email = (
            self.normalize_email(email.strip()).lower()
            if email and email.strip()
            else None
        )

        user = self.model(
            phone_number=phone_number.strip(), email=email, **extra_fields
        )

        user.set_password(password)
        user.save(using=self._db)

        return user
