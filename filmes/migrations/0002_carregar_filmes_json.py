"""Carrega o filmes.json no banco na primeira vez que o `migrate` roda.

Assim o catálogo aparece no frontend e no mobile logo após o primeiro deploy,
mesmo sem rodar o comando `popular_filmes`. Para aplicar alterações feitas
depois no filmes.json, use `python manage.py popular_filmes`.
"""

from django.db import migrations

from filmes.catalogo import carregar_catalogo


def carregar_filmes(apps, schema_editor):
    carregar_catalogo(apps.get_model("filmes", "Filme"))


class Migration(migrations.Migration):

    dependencies = [
        ("filmes", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(carregar_filmes, migrations.RunPython.noop),
    ]
