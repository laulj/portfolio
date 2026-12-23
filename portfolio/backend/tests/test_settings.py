"""Reading typed settings from the environment."""

import os
from unittest import mock

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from portfolio.settings.env import env_bool


class EnvBoolTests(SimpleTestCase):
    def read(self, value, **kwargs):
        with mock.patch.dict(os.environ, {"SOME_FLAG": value}):
            return env_bool("SOME_FLAG", **kwargs)

    def test_false_text_is_false(self):
        """DEBUG=False must really switch debug mode off."""
        for value in ("False", "false", "0", "no", "off", ""):
            with self.subTest(value=value):
                self.assertIs(self.read(value, default=True), False)

    def test_true_text_is_true(self):
        for value in ("True", "true", "1", "yes", " on "):
            with self.subTest(value=value):
                self.assertIs(self.read(value), True)

    def test_missing_variable_uses_the_default(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("SOME_FLAG", None)
            self.assertIs(env_bool("SOME_FLAG"), False)
            self.assertIs(env_bool("SOME_FLAG", default=True), True)

    def test_unknown_text_is_refused(self):
        with self.assertRaises(ImproperlyConfigured):
            self.read("maybe")
