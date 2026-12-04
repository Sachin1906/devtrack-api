from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = "devtrack-local-development-key"
DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]
ROOT_URLCONF = "devtrack.urls"
INSTALLED_APPS = ["issues"]
MIDDLEWARE = []
TEMPLATES = []
WSGI_APPLICATION = "devtrack.wsgi.application"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
