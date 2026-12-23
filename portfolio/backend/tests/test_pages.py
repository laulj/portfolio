"""Handing out the built frontend."""
import tempfile
from pathlib import Path

from django.test import SimpleTestCase, override_settings


class PageTests(SimpleTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.build = Path(folder.name)
        settings = override_settings(FRONTEND_BUILD=self.build)
        settings.enable()
        self.addCleanup(settings.disable)

    def test_every_page_gets_the_frontend(self):
        (self.build / "index.html").write_text("<div id=root></div>")
        for path in ("/", "/dashboard", "/transactions", "/login", "/register", "/profile"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertContains(response, "id=root")
                # Otherwise a browser could keep asking for scripts of an old version
                self.assertIn("no-store", response["Cache-Control"])

    def test_unknown_addresses(self):
        (self.build / "index.html").write_text("<div id=root></div>")
        self.assertContains(self.client.get("/nope"), "id=root", status_code=404)
        self.assertEqual(self.client.get("/api/nope").json()["error"], "Not found.")

    def test_a_missing_build_says_what_to_do(self):
        self.assertContains(self.client.get("/"), "npm run build", status_code=503)
