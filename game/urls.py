import django_eventstream
from django.urls import include, path

from . import views

urlpatterns = [
    path("healthz", views.healthz, name="healthz"),
    path("api/vortex/config", views.vortex_config, name="vortex-config"),
    path("", views.index, name="index"),
    path("player", views.player, name="player"),
    path("<game_slug>", views.game, name="game"),
]
