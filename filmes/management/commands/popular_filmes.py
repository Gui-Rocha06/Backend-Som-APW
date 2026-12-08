"""Carrega o catálogo de filmes a partir do arquivo filmes.json para o banco de dados.

O filmes.json (na raiz do backend) é a fonte única do catálogo: depois de gravado
no banco, os filmes são servidos pela API em GET /api/filmes/ para o frontend
(Vue.js) e para o app mobile (Flutter).

O comando é idempotente: pode rodar a cada deploy sem duplicar filmes. Um filme
já existente (mesmo título e ano) tem seus dados atualizados com os do JSON.
"""

import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from filmes.models import Filme

ARQUIVO_PADRAO = Path(settings.BASE_DIR) / "filmes.json"


def _primeiro_valor(dados, *chaves):
    """Retorna o primeiro valor preenchido entre as chaves aceitas (ex.: "duração" ou "duracao")."""
    for chave in chaves:
        valor = dados.get(chave)
        if valor not in (None, ""):
            return valor
    return None


def converter_filme(dados):
    """Converte um item do JSON (nome, "ano de lançamento", "duração"...) nos campos do model Filme."""
    titulo = str(_primeiro_valor(dados, "nome", "titulo") or "").strip()
    ano = _primeiro_valor(dados, "ano de lançamento", "ano_lancamento")
    if not titulo or ano is None:
        raise ValueError("todo filme precisa de nome e ano de lançamento")

    nota = _primeiro_valor(dados, "nota")
    return {
        "titulo": titulo,
        "ano_lancamento": int(ano),
        "sinopse": str(_primeiro_valor(dados, "sinopse") or "").strip(),
        "genero": str(_primeiro_valor(dados, "genero", "gênero") or "Variados").strip(),
        "imagem": str(_primeiro_valor(dados, "imagem") or "").strip(),
        "duracao": str(_primeiro_valor(dados, "duração", "duracao") or "").strip(),
        "nota": int(float(str(nota).replace(",", "."))) if nota is not None else None,
    }


def ler_filmes(caminho):
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            filmes = json.load(arquivo)
    except FileNotFoundError:
        raise CommandError(f"Arquivo não encontrado: {caminho}")
    except json.JSONDecodeError as erro:
        raise CommandError(f"JSON inválido em {caminho}: {erro}")

    if not isinstance(filmes, list):
        raise CommandError("O arquivo de filmes deve conter uma lista de objetos.")

    convertidos = []
    for posicao, dados in enumerate(filmes, start=1):
        try:
            convertidos.append(converter_filme(dados))
        except (ValueError, TypeError, AttributeError) as erro:
            raise CommandError(f"Filme {posicao} do JSON é inválido: {erro}")
    return convertidos


class Command(BaseCommand):
    help = "Carrega (ou atualiza) os filmes do filmes.json no banco de dados."

    def add_arguments(self, parser):
        parser.add_argument(
            "--arquivo",
            default=str(ARQUIVO_PADRAO),
            help="Caminho do JSON de filmes (padrão: filmes.json na raiz do backend).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        filmes = ler_filmes(options["arquivo"])
        criados = atualizados = 0

        for dados in filmes:
            _, criado = Filme.objects.update_or_create(
                titulo__iexact=dados["titulo"],
                ano_lancamento=dados["ano_lancamento"],
                defaults=dados,
            )
            if criado:
                criados += 1
            else:
                atualizados += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Catálogo carregado do JSON: {criados} filme(s) criado(s), "
                f"{atualizados} atualizado(s). Total no banco: {Filme.objects.count()}."
            )
        )
