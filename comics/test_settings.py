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
    "secure_ssl_redirect": settings.SECURE_SSL_REDIRECT,
    "hsts_seconds": settings.SECURE_HSTS_SECONDS,
    "hsts_include_subdomains": settings.SECURE_HSTS_INCLUDE_SUBDOMAINS,
    "hsts_preload": settings.SECURE_HSTS_PRELOAD,
    "session_cookie_secure": settings.SESSION_COOKIE_SECURE,
    "csrf_cookie_secure": settings.CSRF_COOKIE_SECURE,
    "secure_proxy_ssl_header": getattr(
        settings,
        "SECURE_PROXY_SSL_HEADER",
        None,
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
            "DJANGO_SECURE_SSL_REDIRECT",
            "DJANGO_SECURE_HSTS_SECONDS",
            "DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS",
            "DJANGO_SECURE_HSTS_PRELOAD",
            "DJANGO_SESSION_COOKIE_SECURE",
            "DJANGO_CSRF_COOKIE_SECURE",
            "DJANGO_SECURE_PROXY_SSL_HEADER",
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
        self.assertTrue(settings["secure_ssl_redirect"])
        self.assertEqual(settings["hsts_seconds"], 31536000)
        self.assertTrue(settings["session_cookie_secure"])
        self.assertTrue(settings["csrf_cookie_secure"])

    def test_environment_configures_debug_hosts_and_csrf_origins(self):
        settings = self.load_settings(
            DJANGO_DEBUG="true",
            DJANGO_ALLOWED_HOSTS="comics.example.com,api.example.com",
            DJANGO_CSRF_TRUSTED_ORIGINS=(
                "https://comics.example.com,https://admin.example.com"
            ),
        )

        self.assertTrue(settings["debug"])
        self.assertFalse(settings["secure_ssl_redirect"])
        self.assertEqual(settings["hsts_seconds"], 0)
        self.assertFalse(settings["session_cookie_secure"])
        self.assertFalse(settings["csrf_cookie_secure"])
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

        self.assertTrue(settings["secure_ssl_redirect"])
        self.assertEqual(settings["hsts_seconds"], 31536000)
        self.assertTrue(settings["session_cookie_secure"])
        self.assertTrue(settings["csrf_cookie_secure"])
        self.assertEqual(
            settings["static_backend"],
            "whitenoise.storage.CompressedManifestStaticFilesStorage",
        )
        self.assertTrue(settings["static_root"].endswith("staticfiles"))
        self.assertTrue(settings["whitenoise_middleware"])

    def test_security_settings_can_be_configured_for_deployment_proxy(self):
        settings = self.load_settings(
            DJANGO_DEBUG="false",
            DJANGO_SECURE_SSL_REDIRECT="false",
            DJANGO_SECURE_HSTS_SECONDS="86400",
            DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS="true",
            DJANGO_SECURE_HSTS_PRELOAD="true",
            DJANGO_SESSION_COOKIE_SECURE="true",
            DJANGO_CSRF_COOKIE_SECURE="true",
            DJANGO_SECURE_PROXY_SSL_HEADER="true",
        )

        self.assertFalse(settings["secure_ssl_redirect"])
        self.assertEqual(settings["hsts_seconds"], 86400)
        self.assertTrue(settings["hsts_include_subdomains"])
        self.assertTrue(settings["hsts_preload"])
        self.assertTrue(settings["session_cookie_secure"])
        self.assertTrue(settings["csrf_cookie_secure"])
        self.assertEqual(
            settings["secure_proxy_ssl_header"],
            ["HTTP_X_FORWARDED_PROTO", "https"],
        )
