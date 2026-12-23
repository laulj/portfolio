"""Registering, signing in and out, and changing an account."""
import json

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse

from .support import BackendTestCase, TempMediaMixin, png_bytes

User = get_user_model()


def url(name):
    return reverse(f"backend:api_{name}")


class AccountTestCase(BackendTestCase):
    def sign_in(self, username="alice", password=None):
        return self.client.post(
            url("login"),
            data=json.dumps({"username": username, "password": password or self.password}),
            content_type="application/json",
        )

    def signed_in_as(self):
        user = self.client.get(url("session")).json()["user"]
        return user and user["username"]


class SessionTests(AccountTestCase):
    def test_sign_in_and_out(self):
        self.assertIsNone(self.signed_in_as())
        self.assertEqual(self.sign_in().json()["user"]["username"], "alice")
        self.assertEqual(self.signed_in_as(), "alice")
        self.assertEqual(self.client.post(url("logout")).status_code, 204)
        self.assertIsNone(self.signed_in_as())

    def test_any_case_of_the_username_works(self):
        self.assertEqual(self.sign_in("ALICE").status_code, 200)

    def test_refusals_do_not_say_which_part_was_wrong(self):
        self.make_user("sleeper")
        User.objects.filter(username="sleeper").update(is_active=False)
        answers = {
            self.sign_in("alice", "wrong").content,
            self.sign_in("nobody").content,
            self.sign_in("sleeper").content,
        }
        self.assertEqual(len(answers), 1)
        self.assertIsNone(self.signed_in_as())

    def test_opening_the_address_does_not_sign_out(self):
        """A link or an image on another site must not be able to do it."""
        self.sign_in()
        self.assertEqual(self.client.get(url("logout")).status_code, 405)
        self.assertEqual(self.signed_in_as(), "alice")

    def test_bad_json_is_refused(self):
        response = self.client.post(url("login"), data="nope", content_type="application/json")
        self.assertEqual(response.status_code, 400)

    def test_the_session_hands_out_the_token_that_changes_need(self):
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.user)
        self.assertEqual(strict.post(url("logout")).status_code, 403)
        token = strict.get(url("session")).cookies["csrftoken"].value
        self.assertEqual(strict.post(url("logout"), headers={"X-CSRFToken": token}).status_code, 204)


class RegisterTests(TempMediaMixin, AccountTestCase):
    def register(self, **overrides):
        return self.client.post(url("register"), {
            "username": "newcomer",
            "email": "newcomer@example.com",
            "password1": "An0ther!Pass9",
            "password2": "An0ther!Pass9",
            **overrides,
        })

    def assertRefused(self, field, **overrides):
        before = User.objects.count()
        response = self.register(**overrides)
        self.assertEqual(response.status_code, 400)
        self.assertIn(field, response.json()["fields"])
        self.assertEqual(User.objects.count(), before)

    def test_a_new_account_is_signed_in_and_has_a_portfolio(self):
        self.assertEqual(self.register().status_code, 201)
        self.assertEqual(self.signed_in_as(), "newcomer")
        user = User.objects.get(username="newcomer")
        self.assertTrue(user.check_password("An0ther!Pass9"))
        self.assertEqual([p.name for p in user.whose_portfolio.all()], ["Default"])

    def test_with_a_profile_image(self):
        image = SimpleUploadedFile("me.png", png_bytes(), "image/png")
        answer = self.register(profile_image=image).json()
        self.assertRegex(answer["user"]["image"], r"^/media/profileImg/.+/me\.png$")
        self.assertEqual(self.client.get(answer["user"]["image"]).status_code, 200)

    def test_what_is_refused(self):
        self.assertRefused("email", email="")
        self.assertRefused("email", email="ALICE@example.com")
        self.assertRefused("username", username="ALICE")
        self.assertRefused("password2", password2="Different!23")
        self.assertRefused("password2", password1="12345678", password2="12345678")
        self.assertRefused("profile_image", profile_image=SimpleUploadedFile("me.png", b"<html>", "image/png"))


class ProfileTests(TempMediaMixin, AccountTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)

    def save(self, **overrides):
        return self.client.post(url("profile"), {"username": "alice", "email": "alice@example.com", **overrides})

    def test_rename(self):
        self.assertEqual(self.save(username="Alicia").json()["user"]["username"], "alicia")
        self.assertEqual(self.signed_in_as(), "alicia")

    def test_the_own_name_in_another_case_is_fine(self):
        self.assertEqual(self.save(username="ALICE").status_code, 200)

    def test_names_and_emails_of_others_are_refused_in_any_case(self):
        self.make_user("bob")
        self.assertIn("username", self.save(username="BOB").json()["fields"])
        self.assertIn("email", self.save(email="BOB@example.com").json()["fields"])
        self.user.refresh_from_db()
        self.assertEqual((self.user.username, self.user.email), ("alice", "alice@example.com"))

    def test_saving_without_an_image_keeps_the_old_one(self):
        self.assertIsNone(self.save().json()["user"]["image"])
        uploaded = self.save(profile_image=SimpleUploadedFile("me.png", png_bytes(), "image/png"))
        self.assertEqual(self.save().json()["user"]["image"], uploaded.json()["user"]["image"])

    def test_visitors_are_asked_to_sign_in(self):
        self.client.logout()
        self.assertEqual(self.save().status_code, 401)
        self.assertEqual(self.client.post(url("password"), {}).status_code, 401)


class PasswordTests(AccountTestCase):
    def change(self, **overrides):
        return self.client.post(url("password"), content_type="application/json", data=json.dumps({
            "old_password": self.password,
            "new_password1": "An0ther!Pass9",
            "new_password2": "An0ther!Pass9",
            **overrides,
        }))

    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)

    def test_change_keeps_the_session(self):
        self.assertEqual(self.change().status_code, 204)
        self.assertEqual(self.signed_in_as(), "alice")
        self.assertEqual(self.sign_in(password="An0ther!Pass9").status_code, 200)

    def test_the_current_password_is_needed(self):
        self.assertIn("old_password", self.change(old_password="wrong").json()["fields"])
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(self.password))
