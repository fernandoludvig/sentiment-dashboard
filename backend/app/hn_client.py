"""Coleta de stories do Hacker News via API pública do Algolia (sem auth).

Endpoint:
    https://hn.algolia.com/api/v1/search_by_date?tags=story&hitsPerPage={N}

Opcionalmente filtra por palavra-chave via `&query={termo}`. Sem query, retorna
as stories mais recentes do HN (que já são, na prática, um feed de tecnologia).

Não precisa de credenciais nem User-Agent customizado. Tratamos erros HTTP,
timeout e rate limit (429) com mensagem clara, sem traceback feio.
"""

from __future__ import annotations

from dataclasses import dataclass

import requests

from .config import get_settings

_BASE_URL = "https://hn.algolia.com/api/v1/search_by_date"
_ITEM_URL = "https://news.ycombinator.com/item?id="
_TIMEOUT_SECONDS = 15


class HNFetchError(Exception):
    """Erro tratável ao buscar stories (rate limit, timeout, HTTP, JSON inválido)."""


@dataclass(frozen=True)
class Story:
    id: str
    title: str
    author: str
    score: int
    num_comments: int
    url: str          # link externo da story (cai p/ a discussão do HN se não houver)
    permalink: str    # link da discussão no HN
    created_utc: float


def fetch_new_stories(query: str | None = None, limit: int | None = None) -> list[Story]:
    """Busca as `limit` stories mais recentes do HN.

    Levanta HNFetchError com mensagem clara em caso de falha (sem traceback feio).
    """
    settings = get_settings()
    query = settings.query if query is None else query
    limit = limit or settings.post_limit

    params = {"tags": "story", "hitsPerPage": limit}
    if query:
        params["query"] = query

    try:
        response = requests.get(_BASE_URL, params=params, timeout=_TIMEOUT_SECONDS)
    except requests.Timeout:
        raise HNFetchError(
            f"Timeout ({_TIMEOUT_SECONDS}s) ao acessar a API do Hacker News. Tente novamente."
        ) from None
    except requests.RequestException as exc:
        raise HNFetchError(f"Falha de rede ao acessar o Hacker News: {exc}") from None

    if response.status_code == 429:
        raise HNFetchError(
            "Hacker News (Algolia) retornou 429 (Too Many Requests). "
            "Aguarde alguns segundos antes de tentar de novo."
        )
    if response.status_code != 200:
        raise HNFetchError(
            f"Hacker News retornou HTTP {response.status_code}: {response.reason}"
        )

    try:
        hits = response.json()["hits"]
    except (ValueError, KeyError) as exc:
        raise HNFetchError(f"Resposta do Hacker News em formato inesperado: {exc}") from None

    stories: list[Story] = []
    for hit in hits:
        object_id = str(hit.get("objectID", ""))
        permalink = f"{_ITEM_URL}{object_id}"
        stories.append(
            Story(
                id=object_id,
                title=hit.get("title") or hit.get("story_title") or "[sem título]",
                author=hit.get("author") or "[desconhecido]",
                score=hit.get("points") or 0,
                num_comments=hit.get("num_comments") or 0,
                url=hit.get("url") or permalink,
                permalink=permalink,
                created_utc=float(hit.get("created_at_i") or 0),
            )
        )
    return stories
