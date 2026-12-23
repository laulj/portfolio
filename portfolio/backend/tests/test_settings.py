"""Reading typed settings from the environment."""

import os
import tempfile
from pathlib import Path
from unittest import mock

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from portfolio.settings.env import env_bool, env_secret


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


class EnvSecretTests(SimpleTestCase):
    def read(self, **values):
        with mock.patch.dict(os.environ, values):
            return env_secret("SOME_SECRET")

    def test_the_variable_wins_over_the_file(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "secret"
            file.write_text("from the file\n")
            self.assertEqual(self.read(SOME_SECRET="", SOME_SECRET_FILE=str(file)), "from the file")
            self.assertEqual(self.read(SOME_SECRET="set", SOME_SECRET_FILE=str(file)), "set")

    def test_nothing_set_is_refused(self):
        for values in ({}, {"SOME_SECRET": ""}, {"SOME_SECRET_FILE": "/no/such/file"}):
            with self.subTest(values=values), self.assertRaises(ImproperlyConfigured):
                self.read(**values)
