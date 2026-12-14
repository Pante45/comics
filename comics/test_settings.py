import json
import os
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SETTINGS_PROBE = """
import json
from config import settings
print(json.dumps({
    "debug": settings.DEBUG,
    "allowed_hosts": settings.ALLOWED_HOSTS,
    "csrf_trusted_origins": settings.CSRF_TRUSTED_ORIGINS,
    "static_root": str(settings.STATIC_ROOT),
    "static_backend": settings.STORAGES["staticfiles"]["BACKEND"],
    "whitenoise_middleware": (
        "whitenoise.middleware.WhiteNoiseMiddleware" in settings.MIDDLEWARE
    ),
}))
"""


class ProductionSettingsTests(SimpleTestCase):
    def load_settings(self, **environment):
        env = os.environ.copy()
        for name in (
            "DJANGO_DEBUG",
            "DJANGO_ALLOWED_HOSTS",
            "DJANGO_CSRF_TRUSTED_ORIGINS",
        ):
            env.pop(name, None)
        env.update(environment)
        env["DJANGO_SECRET_KEY"] = "test-only-settings-secret"

        result = subprocess.run(
            [sys.executable, "-c", SETTINGS_PROBE],
            check=True,
            capture_output=True,
            cwd=PROJECT_ROOT,
            env=env,
            text=True,
        )
        return json.loads(result.stdout)

    def test_debug_is_off_by_default_and_local_hosts_remain_allowed(self):
        settings = self.load_settings()

        self.assertFalse(settings["debug"])
        self.assertEqual(
            settings["allowed_hosts"],
            ["localhost", "127.0.0.1"],
        )
        self.assertEqual(
            settings["csrf_trusted_origins"],
            ["http://localhost", "http://127.0.0.1"],
        )

    def test_environment_configures_debug_hosts_and_csrf_origins(self):
        settings = self.load_settings(
            DJANGO_DEBUG="true",
            DJANGO_ALLOWED_HOSTS="comics.example.com,api.example.com",
            DJANGO_CSRF_TRUSTED_ORIGINS=(
                "https://comics.example.com,https://admin.example.com"
            ),
        )

        self.assertTrue(settings["debug"])
        self.assertEqual(
            settings["allowed_hosts"],
            [
                "localhost",
                "127.0.0.1",
                "comics.example.com",
                "api.example.com",
            ],
        )
        self.assertEqual(
            settings["csrf_trusted_origins"],
            [
                "http://localhost",
                "http://127.0.0.1",
                "https://comics.example.com",
                "https://admin.example.com",
            ],
        )

    def test_production_static_files_use_whitenoise(self):
        settings = self.load_settings(DJANGO_DEBUG="false")

        self.assertEqual(
            settings["static_backend"],
            "whitenoise.storage.CompressedManifestStaticFilesStorage",
        )
        self.assertTrue(settings["static_root"].endswith("staticfiles"))
        self.assertTrue(settings["whitenoise_middleware"])
