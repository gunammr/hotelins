import os

from config.settings.base import *  # noqa: F403

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "hotelins-build-only-key")
DEBUG = False
ALLOWED_HOSTS = ["*"]
