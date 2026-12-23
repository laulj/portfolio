from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.forms import AdminUserCreationForm, UserCreationForm

from .models import User, Portfolio, Transaction


class CaseInsensitiveUniqueMixin:
    """Keep the username and the email unique whatever their case."""

    def clean_username(self):
        # Ensure the username is unique in case-insensitive manner
        username = self.cleaned_data['username'].lower()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError(
                User._meta.get_field("username").error_messages["unique"]
            )

        return username

    def clean_email(self):
        # Email is unique as well, so keep it unique in case-insensitive manner
        email = self.cleaned_data['email']
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                User._meta.get_field("email").error_messages["unique"]
            )

        return email


class CustomUserCreationForm(CaseInsensitiveUniqueMixin, UserCreationForm):
    """
    A form that creates a user, with no privileges, from the given username and
    password, and email.
    """

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + (
            "email",
            "profile_image",
        )


class CustomAdminUserCreationForm(CaseInsensitiveUniqueMixin, AdminUserCreationForm):
    """The same rules for a user added in the admin."""

    class Meta(AdminUserCreationForm.Meta):
        model = User
        fields = ("username", "email")


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    add_form = CustomAdminUserCreationForm
    # Django's own form does not ask for an email, which is mandatory here
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("username", "email", "usable_password", "password1", "password2"),
        }),
    )


admin.site.register(Portfolio)
admin.site.register(Transaction)
