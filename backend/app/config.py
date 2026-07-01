"""Carrega a configuração a partir do arquivo .env.

Fonte de dados: API pública do Hacker News (Algolia) — não precisa de
credenciais. A partir da Fase 2 também usamos OpenAI (classificação de
sentimento) e um banco de dados (SQLite local / Postgres no deploy).
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

# Carrega o .env que fica na raiz de backend/ (um nível acima de app/).
load_dotenv()


@dataclass(frozen=True)
class Settings:
    # Coleta (Fase 1)
    query: str          # filtro opcional por palavra-chave ("" = stories mais recentes)
    post_limit: int
    poll_interval_seconds: int
    # IA + banco (Fase 2)
    openai_api_key: str
    database_url: str
    # Alerta (Fase 5)
    sentiment_threshold: float
    # Deploy (Fase 6): URL do frontend em produção (Vercel), para o CORS.
    frontend_url: str


def get_settings() -> Settings:
    return Settings(
        query=os.getenv("HN_QUERY", "").strip(),
        post_limit=int(os.getenv("POST_LIMIT", "10")),
        poll_interval_seconds=int(os.getenv("POLL_INTERVAL_SECONDS", "45")),
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        # Default: SQLite local (arquivo na pasta backend/). No deploy, troque por
        # uma URL Postgres (ex.: postgresql://user:pass@host:5432/dbname).
        database_url=os.getenv("DATABASE_URL", "sqlite:///sentiment.db").strip(),
        sentiment_threshold=float(os.getenv("SENTIMENT_THRESHOLD", "-0.3")),
        frontend_url=os.getenv("FRONTEND_URL", "").strip(),
    )
