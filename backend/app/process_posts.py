"""Script da Fase 2: coleta → filtra novos → classifica → salva.

Fluxo:
  1. Busca as stories mais recentes do Hacker News.
  2. Filtra as que JÁ estão no banco (idempotência por `id`).
  3. Classifica o sentimento das novas via OpenAI (gpt-4o-mini).
  4. Persiste tudo no banco (SQLite local / Postgres no deploy).

Uso:
    cd backend
    source .venv/bin/activate
    python -m app.process_posts
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone

from .config import get_settings
from .db import Database, PostRecord
from .hn_client import HNFetchError, fetch_new_stories
from .sentiment import SentimentError, classify_sentiment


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
        stories = fetch_new_stories()
    except HNFetchError as exc:
        print(f"❌ {exc}\n")
        sys.exit(1)

    with Database() as db:
        db.init_db()

        # Idempotência: descarta o que já foi processado antes.
        existing = db.existing_ids(s.id for s in stories)
        novos = [s for s in stories if s.id not in existing]

        print(
            f"   {len(stories)} coletadas · {len(existing)} já no banco · "
            f"{len(novos)} novas para classificar.\n"
        )

        if not novos:
            print(f"✅ Nada novo. Total no banco: {db.count_posts()}.\n")
            return

        inseridos = 0
        for i, story in enumerate(novos, start=1):
            try:
                result = classify_sentiment(story.title)
            except SentimentError as exc:
                print(f"   ⚠️  #{i} pulada ({story.id}): {exc}")
                continue

            record = PostRecord(
                id=story.id,
                title=story.title,
                author=story.author,
                score=story.score,
                num_comments=story.num_comments,
                url=story.url,
                permalink=story.permalink,
                created_utc=story.created_utc,
                sentiment=result["sentiment"],
                sentiment_score=result["score"],
                processed_at=datetime.now(timezone.utc).isoformat(),
            )
            if db.insert_post(record):
                inseridos += 1

            emoji = {"positivo": "🟢", "neutro": "⚪", "negativo": "🔴"}.get(
                result["sentiment"], "⚪"
            )
            print(
                f"   {emoji} [{result['sentiment']:>8} {result['score']:+.2f}] {story.title}"
            )

        print(
            f"\n✅ {inseridos} novas stories salvas. Total no banco: {db.count_posts()}.\n"
        )


if __name__ == "__main__":
    process()
