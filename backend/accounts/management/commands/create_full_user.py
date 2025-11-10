from __future__ import annotations

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create or update a Django user with full name, email, and password."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True, help="Unique username for the user.")
        parser.add_argument("--email", required=True, help="Email address.")
        parser.add_argument("--password", help="Password (optional, leaves unusable if omitted).")
        parser.add_argument("--first-name", default="", help="First name.")
        parser.add_argument("--last-name", default="", help="Last name.")
        parser.add_argument(
            "--staff",
            action="store_true",
            help="Grant staff status (is_staff=True).",
        )
        parser.add_argument(
            "--superuser",
            action="store_true",
            help="Grant superuser status (implies staff).",
        )

    def handle(self, *args, **options):
        username = options["username"].strip()
        email = options["email"].strip()
        password = options.get("password")
        first_name = options.get("first_name", "").strip()
        last_name = options.get("last_name", "").strip()
        is_staff = bool(options.get("staff"))
        is_superuser = bool(options.get("superuser"))

        if is_superuser:
            is_staff = True

        if not username:
            raise CommandError("Username cannot be empty.")
        if not email:
            raise CommandError("Email cannot be empty.")

        User = get_user_model()

        user, created = User.objects.get_or_create(username=username)
        user.email = email
        user.first_name = first_name
        user.last_name = last_name
        user.is_staff = is_staff
        user.is_superuser = is_superuser
        user.is_active = True

        if password:
            user.set_password(password)
        elif created:
            user.set_unusable_password()

        user.save()

        verb = "Created" if created else "Updated"
        self.stdout.write(
            self.style.SUCCESS(
                f"{verb} user '{username}' (id={user.pk}, staff={user.is_staff}, superuser={user.is_superuser})."
            )
        )

