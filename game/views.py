from django.conf import settings
from django.db import connections
from django.http import HttpRequest, HttpResponseNotFound, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from redis import Redis

from game import models, services


@require_GET
@never_cache
def healthz(request: HttpRequest):
    components = {"database": "unhealthy", "redis": "unhealthy"}
    healthy = True

    try:
        with connections["default"].cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        components["database"] = "healthy"
    except Exception:
        healthy = False

    redis_client = Redis(
        host=settings.REDIS_HOST,
        port=6379,
        socket_connect_timeout=1,
        socket_timeout=1,
    )
    try:
        redis_client.ping()
        components["redis"] = "healthy"
    except Exception:
        healthy = False
    finally:
        redis_client.close()

    return JsonResponse(
        {"status": "healthy" if healthy else "unhealthy", "components": components},
        status=200 if healthy else 503,
    )


@require_GET
@never_cache
def vortex_config(request: HttpRequest):
    vortex_origin = settings.VORTEX_PUBLIC_URL
    sdk_url = settings.VORTEX_SDK_URL

    if not vortex_origin and not sdk_url:
        return JsonResponse({"enabled": False})
    if not vortex_origin or not sdk_url:
        return JsonResponse(
            {"enabled": False, "error": "Vortex runtime configuration is incomplete"},
            status=503,
        )

    return JsonResponse(
        {
            "enabled": True,
            "vortexOrigin": vortex_origin,
            "sdkUrl": sdk_url,
        }
    )


def index(request: HttpRequest):
    """
    Show the first game page with the player creation form always visible.
    """

    games = models.Game.objects.all()

    if not games.exists():
        return HttpResponseNotFound("Game not found.")

    player = services.get_player(request.session.session_key)

    game = games.first()

    context = {
        "game": game,
        "game_choices": games,
        "player": player,
        "show_player_creation_form": True,
    }

    return render(request, "game/game.html", context)


def player(request: HttpRequest):

    if request.method == "POST":
        username = request.POST.get("username", "-")
        services.create_player(request, username)

    game = get_object_or_404(models.Game, slug=request.POST.get("game_slug"))

    return redirect("game", game.slug)


def game(request, game_slug):

    game = get_object_or_404(models.Game, slug=game_slug)

    player = services.get_player(request.session.session_key)

    context = {
        "game": game,
        "game_choices": [game],
        "player": player,
        "show_player_creation_form": player is None,
        "leaderboard_answer_count": services.LEADERBOARD_ANSWER_COUNT,
    }

    return render(request, "game/game.html", context)
