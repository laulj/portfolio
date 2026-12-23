from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .account_forms import AdminAddUserForm
from .models import Portfolio, Transaction, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    add_form = AdminAddUserForm
    # Django's own form does not ask for an email, which is mandatory here
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("username", "email", "usable_password", "password1", "password2"),
        }),
    )


admin.site.register(Portfolio)
admin.site.register(Transaction)
