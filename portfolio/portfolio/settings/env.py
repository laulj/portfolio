"""Helpers to read typed settings from environment variables."""
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

TRUE_VALUES = {"true", "1", "yes", "on"}
FALSE_VALUES = {"false", "0", "no", "off", ""}


def env_bool(name, default=False):
    """Read a boolean environment variable.

    Environment variables are always text and any non-empty text is truthy, so
    using ``os.environ["DEBUG"]`` directly keeps debug mode on for "False".
    """
    raw = os.environ.get(name)
    if raw is None:
        return default
    value = raw.strip().lower()
    if value in TRUE_VALUES:
        return True
    if value in FALSE_VALUES:
        return False
    raise ImproperlyConfigured(f"{name} must be True or False.")


def env_secret(name):
    """Read a secret from ``name``, or from the file that ``name_FILE`` points to."""
    value = os.environ.get(name, "").strip()
    file = os.environ.get(f"{name}_FILE")
    if not value and file and Path(file).exists():
        value = Path(file).read_text().strip()
    if not value:
        raise ImproperlyConfigured(f"Set {name}, for example in .env (see .env.example).")
    return value


def env_list(name):
    """Read a comma-separated environment variable, ignoring blanks."""
    return [item.strip() for item in os.environ.get(name, "").split(",") if item.strip()]
