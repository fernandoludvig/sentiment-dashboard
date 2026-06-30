"""Carrega a configuração a partir do arquivo .env.

Fonte de dados: API pública do Hacker News (Algolia) — não precisa de
credenciais. O .env só guarda parâmetros de coleta e, futuramente, a chave da
OpenAI (Fase 2).
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

# Carrega o .env que fica na raiz de backend/ (um nível acima de app/).
load_dotenv()


@dataclass(frozen=True)
class Settings:
    query: str          # filtro opcional por palavra-chave ("" = stories mais recentes)
    post_limit: int
    poll_interval_seconds: int


def get_settings() -> Settings:
    return Settings(
        query=os.getenv("HN_QUERY", "").strip(),
        post_limit=int(os.getenv("POST_LIMIT", "10")),
        poll_interval_seconds=int(os.getenv("POLL_INTERVAL_SECONDS", "45")),
    )
