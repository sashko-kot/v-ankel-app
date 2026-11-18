from config.settings import *  # noqa: F403

ROOT_URLCONF = "preview_urls"
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / ".figma" / "make" / "preview.sqlite3",  # noqa: F405
    }
}
