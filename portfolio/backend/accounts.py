"""Signing in and out, and the account itself, as JSON."""
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.debug import sensitive_post_parameters

from .account_forms import ProfileForm, RegisterForm
from .api import BadJson, api, invalid, problem, read_json
from .models import Portfolio, User


def user_json(user):
    # Without an upload the page draws the initials instead
    uploaded = user.profile_image and user.profile_image.name != "default.png"
    return {
        "username": user.username,
        "email": user.email,
        "image": user.profile_image.url if uploaded else None,
    }


@ensure_csrf_cookie
def session(request):
    """Who is signed in. Also hands out the token that changes need."""
    user = user_json(request.user) if request.user.is_authenticated else None
    return JsonResponse({"user": user})


def post_only(view):
    def wrapper(request):
        if request.method != "POST":
            return problem("This method is not allowed here.", 405)
        return view(request)

    return wrapper


@post_only
@sensitive_post_parameters()
def sign_in(request):
    try:
        data = read_json(request)
    except BadJson:
        return problem("The request must be a JSON object.", 400)
    user = authenticate(
        request, username=str(data.get("username", "")), password=str(data.get("password", ""))
    )
    if user is None:
        return problem("That username and password don't match.", 400)
    login(request, user)
    return JsonResponse({"user": user_json(user)})


@post_only
def sign_out(request):
    logout(request)
    return HttpResponse(status=204)


@post_only
@sensitive_post_parameters()
def register(request):
    form = RegisterForm(request.POST, request.FILES)
    if not form.is_valid():
        return invalid(form)
    with transaction.atomic():
        user = form.save()
        Portfolio.objects.create(user=user, name="Default")
    login(request, user)
    return JsonResponse({"user": user_json(user)}, status=201)


@api("POST", reads_json=False)
def profile(request):
    # A fresh copy: a refused change must not show up in the signed in user
    form = ProfileForm(request.POST, request.FILES, instance=User.objects.get(pk=request.user.pk))
    if not form.is_valid():
        return invalid(form)
    return JsonResponse({"user": user_json(form.save())})


@api("POST")
@sensitive_post_parameters()
def password(request):
    form = PasswordChangeForm(request.user, request.json)
    if not form.is_valid():
        return invalid(form)
    form.save()
    update_session_auth_hash(request, form.user)
    return HttpResponse(status=204)
