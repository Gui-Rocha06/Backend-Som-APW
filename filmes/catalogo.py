"""Leitura do filmes.json e gravação do catálogo no banco de dados.

Usado pelo comando `popular_filmes` e pela migração 0002, que carrega o
catálogo automaticamente na primeira vez que o `migrate` roda.
"""

import json
from pathlib import Path

ARQUIVO_FILMES = Path(__file__).resolve().parent.parent / "filmes.json"


class CatalogoInvalido(Exception):
    """O arquivo de filmes não existe ou tem um formato inválido."""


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


def ler_filmes(caminho=ARQUIVO_FILMES):
    """Lê o JSON e devolve a lista de filmes já no formato do model."""
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            filmes = json.load(arquivo)
    except FileNotFoundError:
        raise CatalogoInvalido(f"Arquivo não encontrado: {caminho}")
    except json.JSONDecodeError as erro:
        raise CatalogoInvalido(f"JSON inválido em {caminho}: {erro}")

    if not isinstance(filmes, list):
        raise CatalogoInvalido("O arquivo de filmes deve conter uma lista de objetos.")

    convertidos = []
    for posicao, dados in enumerate(filmes, start=1):
        try:
            convertidos.append(converter_filme(dados))
        except (ValueError, TypeError, AttributeError) as erro:
            raise CatalogoInvalido(f"Filme {posicao} do JSON é inválido: {erro}")
    return convertidos


def carregar_catalogo(modelo_filme, caminho=ARQUIVO_FILMES):
    """Cria ou atualiza (mesmo título e ano) cada filme do JSON. Retorna (criados, atualizados)."""
    criados = atualizados = 0
    for dados in ler_filmes(caminho):
        _, criado = modelo_filme.objects.update_or_create(
            titulo__iexact=dados["titulo"],
            ano_lancamento=dados["ano_lancamento"],
            defaults=dados,
        )
        if criado:
            criados += 1
        else:
            atualizados += 1
    return criados, atualizados
