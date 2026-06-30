"""Script da Fase 1: busca as últimas N stories do Hacker News e imprime no console.

Usa a API pública do Algolia — não precisa de nenhuma credencial.

Uso:
    cd backend
    source .venv/bin/activate
    python -m app.fetch_posts
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone

from .config import get_settings
from .hn_client import HNFetchError, fetch_new_stories


def fetch_latest_posts() -> None:
    settings = get_settings()

    alvo = f'"{settings.query}"' if settings.query else "stories mais recentes"
    print(f"\n📡 Buscando as {settings.post_limit} {alvo} do Hacker News...\n")

    try:
        stories = fetch_new_stories()
    except HNFetchError as exc:
        print(f"❌ {exc}\n")
        sys.exit(1)

    if not stories:
        print("Nenhuma story encontrada.\n")
        return

    for i, story in enumerate(stories, start=1):
        created = datetime.fromtimestamp(story.created_utc, tz=timezone.utc)

        print(f"{'─' * 70}")
        print(f"#{i}  {story.title}")
        print(
            f"     🆔 {story.id}   👤 {story.author}   ⬆️  {story.score}   "
            f"💬 {story.num_comments}   🕒 {created:%Y-%m-%d %H:%M UTC}"
        )
        print(f"     🔗 {story.permalink}")

    print(f"{'─' * 70}\n✅ Concluído. {len(stories)} stories listadas.\n")


if __name__ == "__main__":
    fetch_latest_posts()
