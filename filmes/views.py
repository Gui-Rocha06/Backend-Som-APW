from django.contrib.auth.models import User
from django.db import IntegrityError
from django.db.models import Q
from django.http import HttpResponse
from rest_framework import generics, mixins, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Favorito, Filme
from .serializers import (
    CadastroViceFlixSerializer,
    FavoritoSerializer,
    FilmeSerializer,
    LoginViceFlixSerializer,
)


def home(request):
    return HttpResponse("ViceFlix API - Plataforma de Filmes Online")


class CadastroViceFlixView(generics.CreateAPIView):
    """Cadastro público de novos usuários do ViceFlix."""

    queryset = User.objects.all()
    serializer_class = CadastroViceFlixSerializer
    permission_classes = [AllowAny]


class LoginView(TokenObtainPairView):
    """Autenticação JWT via username ou e-mail e senha."""

    serializer_class = LoginViceFlixSerializer
    permission_classes = [AllowAny]


class FilmeViewSet(viewsets.ModelViewSet):
    """Catálogo de filmes com consulta pública e filtros por título/gênero."""

    serializer_class = FilmeSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]
        return [IsAdminUser()]

    def get_queryset(self):
        queryset = Filme.objects.all().order_by("-id")
        titulo = self.request.query_params.get("titulo")
        genero = self.request.query_params.get("genero")
        busca = (
            self.request.query_params.get("search")
            or self.request.query_params.get("busca")
            or self.request.query_params.get("q")
        )

        if titulo:
            queryset = queryset.filter(titulo__icontains=titulo.strip())
        if genero:
            queryset = queryset.filter(genero__icontains=genero.strip())
        if busca:
            termo = busca.strip()
            queryset = queryset.filter(
                Q(titulo__icontains=termo) | Q(genero__icontains=termo)
            )
        return queryset


class FavoritoViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """Gerenciamento de filmes favoritos exclusivos do usuário autenticado."""

    serializer_class = FavoritoSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Favorito.objects.filter(usuario=self.request.user)
            .select_related("filme")
            .order_by("-id")
        )

    def perform_create(self, serializer):
        try:
            serializer.save(usuario=self.request.user)
        except IntegrityError:
            raise ValidationError({"filme": "Este filme já está nos seus favoritos."})
