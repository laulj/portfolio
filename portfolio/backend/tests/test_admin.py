"""Adding a user in Django's admin."""

from django.contrib.auth import get_user_model
from django.urls import reverse

from .support import BackendTestCase

User = get_user_model()


class AdminUserTests(BackendTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(
            User.objects.create_superuser("root", "root@example.com", self.password)
        )

    def payload(self, **overrides):
        return {
            "username": "carol",
            "email": "carol@example.com",
            "usable_password": "true",
            "password1": self.password,
            "password2": self.password,
            **overrides,
        }

    def test_a_user_can_be_added(self):
        url = reverse("admin:backend_user_add")
        self.assertContains(self.client.get(url), 'name="email"')
        self.assertEqual(self.client.post(url, self.payload()).status_code, 302)
        self.assertTrue(User.objects.get(username="carol").check_password(self.password))

    def test_a_username_differing_only_by_case_is_refused(self):
        response = self.client.post(
            reverse("admin:backend_user_add"), self.payload(username="ALICE")
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(username__iexact="alice").count(), 1)
