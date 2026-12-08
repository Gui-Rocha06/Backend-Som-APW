"""Rotas da API ViceFlix."""

from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from filmes.views import (
    CadastroViceFlixView,
    FavoritoViewSet,
    FilmeViewSet,
    LoginView,
    home,
)

router = DefaultRouter()
router.register(r"filmes", FilmeViewSet, basename="filme")
router.register(r"favoritos", FavoritoViewSet, basename="favorito")

urlpatterns = [
    path("", home),
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),

    # Autenticação usada pelo frontend Vue.js
    path("api/cadastro/", CadastroViceFlixView.as_view(), name="cadastro"),
    path("api/login/", LoginView.as_view(), name="login"),

    # Autenticação usada pelo app mobile (Flutter)
    path("api/usuarios/cadastro/", CadastroViceFlixView.as_view(), name="usuarios_cadastro"),
    path("api/token/", LoginView.as_view(), name="token_obtain_pair"),

    # Renovação do access token (frontend e mobile)
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
]
