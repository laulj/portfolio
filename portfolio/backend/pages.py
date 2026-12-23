"""Hands the browser the built frontend, which then draws the page itself."""
from django.conf import settings
from django.http import HttpResponse
from django.views.decorators.cache import never_cache
from django.views.static import serve

NOT_BUILT = (
    "The frontend is not built yet. Run `npm ci && npm run build` in frontend/, "
    "or use `npm run dev` there while working on it."
)


@never_cache
def page(request, status=200, **kwargs):
    index = settings.FRONTEND_BUILD / "index.html"
    if not index.exists():
        return HttpResponse(NOT_BUILT, status=503, content_type="text/plain")
    return HttpResponse(index.read_bytes(), status=status)


def unknown_page(request, **kwargs):
    """The frontend shows "page not found"; browsers and robots get the 404."""
    return page(request, status=404)


def media(request, path):
    """Profile images. Fine at this scale; put a web server in front for more."""
    return serve(request, path, document_root=settings.MEDIA_ROOT)
