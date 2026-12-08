from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Filme(models.Model):
    """Representa um filme disponível no catálogo do ViceFlix."""

    titulo = models.CharField(max_length=200)
    sinopse = models.TextField()
    genero = models.CharField(max_length=100)
    ano_lancamento = models.PositiveIntegerField()
    imagem = models.URLField(max_length=500)
    duracao = models.CharField(max_length=30, blank=True, default="")
    nota = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Filme"
        verbose_name_plural = "Filmes"

    def __str__(self):
        return f"{self.titulo} ({self.ano_lancamento})"


class Favorito(models.Model):
    """Associa um filme favoritado a um usuário autenticado."""

    usuario = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="favoritos",
    )
    filme = models.ForeignKey(
        Filme,
        on_delete=models.CASCADE,
        related_name="favoritos",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "filme"],
                name="unique_favorito_usuario_filme",
            )
        ]
        ordering = ["-id"]
        verbose_name = "Favorito"
        verbose_name_plural = "Favoritos"

    def __str__(self):
        return f"{self.usuario.username} - {self.filme.titulo}"
