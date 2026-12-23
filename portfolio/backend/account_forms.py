"""Checks on usernames and emails, shared by the app and the admin."""
from django import forms
from django.contrib.auth.forms import AdminUserCreationForm, UserCreationForm

from .models import User


class CaseInsensitiveUniqueMixin:
    """Keep the username and the email unique whatever their case.

    People sign in with any case, so BOB next to bob would lock both out.
    """

    def refuse_if_taken(self, field, value):
        others = User.objects.filter(**{f"{field}__iexact": value}).exclude(pk=self.instance.pk)
        if others.exists():
            raise forms.ValidationError(User._meta.get_field(field).error_messages["unique"])
        return value

    def clean_username(self):
        return self.refuse_if_taken("username", self.cleaned_data["username"].lower())

    def clean_email(self):
        return self.refuse_if_taken("email", self.cleaned_data["email"])


class RegisterForm(CaseInsensitiveUniqueMixin, UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "profile_image")


class ProfileForm(CaseInsensitiveUniqueMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ("username", "email", "profile_image")


class AdminAddUserForm(CaseInsensitiveUniqueMixin, AdminUserCreationForm):
    class Meta(AdminUserCreationForm.Meta):
        model = User
        fields = ("username", "email")
