"""CLI da Fase 2: coleta → filtra novos → classifica → salva.

A lógica de processamento vive em `app/pipeline.py` (compartilhada com a API da
Fase 3). Este script é apenas a interface de linha de comando.

Uso:
    cd backend
    source .venv/bin/activate
    python -m app.process_posts
"""

from __future__ import annotations

import sys

from .config import get_settings
from .hn_client import HNFetchError
from .pipeline import process_batch


def process() -> None:
    settings = get_settings()

    # Falha cedo e claro se a chave da OpenAI não estiver configurada.
    if not settings.openai_api_key or settings.openai_api_key.startswith("sua_"):
        print(
            "❌ OPENAI_API_KEY não configurada. Defina-a em backend/.env antes de processar.\n"
        )
        sys.exit(1)

    print("\n📡 Buscando stories do Hacker News...")
    try:
        result = process_batch()
    except HNFetchError as exc:
        print(f"❌ {exc}\n")
        sys.exit(1)

    print(
        f"   {result.collected} coletadas · {result.already_in_db} já no banco · "
        f"{len(result.new_posts)} novas classificadas"
        + (f" · {result.skipped} puladas (erro de IA)" if result.skipped else "")
        + ".\n"
    )

    for post in result.new_posts:
        emoji = {"positivo": "🟢", "neutro": "⚪", "negativo": "🔴"}.get(
            post["sentiment"], "⚪"
        )
        print(
            f"   {emoji} [{post['sentiment']:>8} {post['sentiment_score']:+.2f}] {post['title']}"
        )

    print(f"\n✅ Concluído. Total no banco: {result.total_in_db}.\n")


if __name__ == "__main__":
    process()
