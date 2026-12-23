from django.contrib import admin
from django.urls import include, path, re_path

from backend.pages import media

urlpatterns = [
    path("admin/", admin.site.urls),
    re_path(r"^media/(?P<path>.*)$", media),
    # Last, because it answers every other address with the frontend
    path("", include("backend.urls")),
]
