from __future__ import annotations

import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Custom user model that replaces the default integer primary key with a UUID.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

