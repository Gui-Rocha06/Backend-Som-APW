"""Carrega o catálogo de filmes a partir do arquivo filmes.json para o banco de dados.

O filmes.json (na raiz do backend) é a fonte única do catálogo: depois de gravado
no banco, os filmes são servidos pela API em GET /api/filmes/ para o frontend
(Vue.js) e para o app mobile (Flutter).

O comando é idempotente: pode rodar a cada deploy sem duplicar filmes. Um filme
já existente (mesmo título e ano) tem seus dados atualizados com os do JSON.
"""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from filmes.catalogo import ARQUIVO_FILMES, CatalogoInvalido, carregar_catalogo
from filmes.models import Filme


class Command(BaseCommand):
    help = "Carrega (ou atualiza) os filmes do filmes.json no banco de dados."

    def add_arguments(self, parser):
        parser.add_argument(
            "--arquivo",
            default=str(ARQUIVO_FILMES),
            help="Caminho do JSON de filmes (padrão: filmes.json na raiz do backend).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        try:
            criados, atualizados = carregar_catalogo(Filme, options["arquivo"])
        except CatalogoInvalido as erro:
            raise CommandError(str(erro))

        self.stdout.write(
            self.style.SUCCESS(
                f"Catálogo carregado do JSON: {criados} filme(s) criado(s), "
                f"{atualizados} atualizado(s). Total no banco: {Filme.objects.count()}."
            )
        )
