"""Helpers to read typed settings from environment variables."""
import os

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


def env_list(name):
    """Read a comma-separated environment variable, ignoring blanks."""
    return [item.strip() for item in os.environ.get(name, "").split(",") if item.strip()]
