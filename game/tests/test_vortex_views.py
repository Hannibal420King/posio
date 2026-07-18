from unittest.mock import patch

from django.test import TestCase, override_settings


class VortexConfigViewTests(TestCase):
    @override_settings(VORTEX_PUBLIC_URL="", VORTEX_SDK_URL="")
    def test_config_is_disabled_for_standalone_runtime(self):
        response = self.client.get("/api/vortex/config")

        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content, {"enabled": False})
        self.assertIn("no-store", response.headers["Cache-Control"])

    @override_settings(
        VORTEX_PUBLIC_URL="https://vortex.example",
        VORTEX_SDK_URL="https://vortex.example/sdk/v1/vortex-game-sdk.js",
    )
    def test_config_exposes_only_public_sdk_values(self):
        response = self.client.get("/api/vortex/config")

        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(
            response.content,
            {
                "enabled": True,
                "vortexOrigin": "https://vortex.example",
                "sdkUrl": "https://vortex.example/sdk/v1/vortex-game-sdk.js",
            },
        )

    @override_settings(
        VORTEX_PUBLIC_URL="https://vortex.example",
        VORTEX_SDK_URL="",
    )
    def test_incomplete_config_fails_closed(self):
        response = self.client.get("/api/vortex/config")

        self.assertEqual(response.status_code, 503)
        self.assertFalse(response.json()["enabled"])


class HealthViewTests(TestCase):
    @patch("game.views.Redis")
    def test_health_requires_database_and_redis(self, redis_class):
        redis_class.return_value.ping.return_value = True

        response = self.client.get("/healthz")

        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(
            response.content,
            {
                "status": "healthy",
                "components": {"database": "healthy", "redis": "healthy"},
            },
        )
        redis_class.return_value.close.assert_called_once_with()

    @patch("game.views.Redis")
    def test_health_reports_redis_failure_without_error_details(self, redis_class):
        redis_class.return_value.ping.side_effect = ConnectionError("secret endpoint")

        response = self.client.get("/healthz")

        self.assertEqual(response.status_code, 503)
        self.assertJSONEqual(
            response.content,
            {
                "status": "unhealthy",
                "components": {"database": "healthy", "redis": "unhealthy"},
            },
        )
        self.assertNotIn(b"secret endpoint", response.content)
