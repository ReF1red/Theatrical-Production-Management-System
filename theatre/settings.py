import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_SOURCE = os.environ.get("THEATRE_DATA_SOURCE", "orm")
SQLITE_PATH = Path(os.environ.get(
    "THEATRE_SQLITE_PATH", str(DATA_DIR / "theatre.sqlite"),
))
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY", "theatre-local-development-key-for-pr5",
)
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]

INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "homepage.apps.HomepageConfig",
    "repertoire.apps.RepertoireConfig",
    "performances.apps.PerformancesConfig",
    "reservations.apps.ReservationsConfig",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "theatre.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "homepage.context_processors.project",
            ],
        },
    },
]
WSGI_APPLICATION = "theatre.wsgi.application"
ASGI_APPLICATION = "theatre.asgi.application"
DATABASES = {"default": {
    "ENGINE": "django.db.backends.sqlite3",
    "NAME": os.environ.get(
        "THEATRE_ORM_PATH", str(DATA_DIR / "theatre_orm.sqlite3"),
    ),
}}
LANGUAGE_CODE = "ru-ru"
TIME_ZONE = "Europe/Moscow"
USE_I18N = True
USE_TZ = True
STATIC_URL = "/static/"
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(os.environ.get("THEATRE_MEDIA_ROOT", BASE_DIR / "media"))
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

if DEBUG and DATA_SOURCE == "orm":
    INSTALLED_APPS += ["debug_toolbar"]
    MIDDLEWARE.insert(0, "debug_toolbar.middleware.DebugToolbarMiddleware")
    INTERNAL_IPS = ["127.0.0.1"]

INSTALLED_APPS = [
    'django.contrib.admin', 'django.contrib.auth',
    'django.contrib.contenttypes', 'django.contrib.sessions',
    'django.contrib.messages',
] + INSTALLED_APPS
MIDDLEWARE[1:1] = [
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
]
TEMPLATES[0]['OPTIONS']['context_processors'] += [
    'django.contrib.auth.context_processors.auth',
    'django.contrib.messages.context_processors.messages',
]
