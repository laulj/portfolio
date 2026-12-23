import os
from pathlib import Path

from .settings import DEBUG

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# `npm run build` in frontend/ writes the pages here
FRONTEND_BUILD = BASE_DIR / 'frontend_build'

# Static files are served by WhiteNoise, so no separate file host is needed
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [FRONTEND_BUILD] if FRONTEND_BUILD.exists() else []


def WHITENOISE_IMMUTABLE_FILE_TEST(path, url):
    """Vite puts a content hash in the names under assets/: cache those for good."""
    return url.startswith('/static/assets/')


# Uploaded profile images
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / (os.environ.get('MEDIA_PATH') or 'media')

STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {
        'BACKEND': (
            'django.contrib.staticfiles.storage.StaticFilesStorage'
            if DEBUG
            else 'whitenoise.storage.CompressedStaticFilesStorage'
        ),
    },
}
