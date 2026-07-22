from pathlib import Path

from django.test import Client, SimpleTestCase, TestCase, override_settings

from game import models


class VortexGatewayConfigurationTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.configuration = (
            Path(__file__).resolve().parents[2] / "vortex" / "nginx.conf"
        ).read_text(encoding="utf-8")

    def test_gateway_preserves_the_external_http_scheme(self):
        self.assertIn(
            "map $http_x_forwarded_proto $upstream_forwarded_proto {",
            self.configuration,
        )
        self.assertIn(
            "proxy_set_header X-Forwarded-Proto $upstream_forwarded_proto;",
            self.configuration,
        )
        self.assertNotIn(
            "proxy_set_header X-Forwarded-Proto $scheme;", self.configuration
        )

    def test_websocket_upgrade_headers_are_unchanged(self):
        self.assertIn("proxy_set_header Upgrade $http_upgrade;", self.configuration)
        self.assertIn(
            "proxy_set_header Connection $connection_upgrade;", self.configuration
        )


@override_settings(
    ALLOWED_HOSTS=["posio.example"],
    CSRF_TRUSTED_ORIGINS=[],
)
class SecurePlayerCreationTests(TestCase):
    def setUp(self):
        self.game = models.Game.objects.create(
            name="Cities",
            slug="cities",
            title="Locate Cities",
            description="Locate a city on the map.",
        )

    def test_vortex_https_origin_can_submit_the_csrf_protected_player_form(self):
        client = Client(enforce_csrf_checks=True)
        response = client.get(
            "/",
            HTTP_HOST="posio.example",
            HTTP_X_FORWARDED_PROTO="https",
        )

        self.assertEqual(response.status_code, 200)
        csrf_token = client.cookies["csrftoken"].value

        response = client.post(
            "/player",
            {
                "csrfmiddlewaretoken": csrf_token,
                "username": "Vortex Player",
                "game_slug": self.game.slug,
            },
            HTTP_HOST="posio.example",
            HTTP_ORIGIN="https://posio.example",
            HTTP_X_FORWARDED_PROTO="https",
        )

        self.assertRedirects(response, "/cities", fetch_redirect_response=False)
        self.assertTrue(
            models.Player.objects.filter(username="Vortex Player").exists()
        )

    def test_internal_http_scheme_rejects_an_https_origin(self):
        client = Client(enforce_csrf_checks=True)
        response = client.get(
            "/",
            HTTP_HOST="posio.example",
            HTTP_X_FORWARDED_PROTO="http",
        )
        csrf_token = client.cookies["csrftoken"].value

        response = client.post(
            "/player",
            {
                "csrfmiddlewaretoken": csrf_token,
                "username": "Vortex Player",
                "game_slug": self.game.slug,
            },
            HTTP_HOST="posio.example",
            HTTP_ORIGIN="https://posio.example",
            HTTP_X_FORWARDED_PROTO="http",
        )

        self.assertEqual(response.status_code, 403)
