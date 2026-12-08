from django.contrib import admin

from .models import Favorito, Filme


@admin.register(Filme)
class FilmeAdmin(admin.ModelAdmin):
    list_display = ["id", "titulo", "genero", "ano_lancamento", "duracao", "nota", "created_at"]
    search_fields = ["titulo", "genero", "sinopse"]
    list_filter = ["genero", "ano_lancamento"]


@admin.register(Favorito)
class FavoritoAdmin(admin.ModelAdmin):
    list_display = ["id", "usuario", "filme", "created_at"]
    search_fields = ["usuario__username", "usuario__email", "filme__titulo"]
    list_filter = ["created_at"]
