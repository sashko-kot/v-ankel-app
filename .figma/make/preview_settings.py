from config.settings import *  # noqa: F403

ROOT_URLCONF = "preview_urls"
# Only the sandbox is embedded in Figma. Keep production middleware unchanged.
MIDDLEWARE = [
    middleware for middleware in MIDDLEWARE
    if middleware != "django.middleware.clickjacking.XFrameOptionsMiddleware"
]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / ".figma" / "make" / "preview.sqlite3",  # noqa: F405
    }
}
