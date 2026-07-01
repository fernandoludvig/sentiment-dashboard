"""Pipeline de processamento reutilizável (Fase 2 + Fase 3).

`process_batch()` executa um ciclo completo: coleta → filtra os já vistos →
classifica os novos → salva. Retorna os posts novos (já classificados) para
que o loop de polling da API possa fazer broadcast via WebSocket.

É usado tanto pelo CLI (`process_posts.py`) quanto pelo loop de background
(`main.py`). É síncrono/bloqueante — na API roda dentro de `asyncio.to_thread`.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone

from .db import Database, PostRecord
from .hn_client import fetch_new_stories
from .sentiment import SentimentError, classify_sentiment


@dataclass
class BatchResult:
    collected: int          # quantas stories foram coletadas do HN
    already_in_db: int      # quantas já estavam no banco (ignoradas)
    skipped: int            # quantas falharam na classificação (puladas)
    new_posts: list[dict]   # posts novos, já classificados e salvos
    total_in_db: int        # total de posts no banco após este lote
    recent_avg: float       # média do sentimento dos 20 posts mais recentes


def process_batch() -> BatchResult:
    """Roda um ciclo do pipeline e devolve o que há de novo."""
    stories = fetch_new_stories()

    new_posts: list[dict] = []
    skipped = 0

    with Database() as db:
        db.init_db()

        # Idempotência: não reprocessa o que já está no banco.
        existing = db.existing_ids(s.id for s in stories)
        novos = [s for s in stories if s.id not in existing]

        for story in novos:
            try:
                result = classify_sentiment(story.title)
            except SentimentError:
                skipped += 1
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
                new_posts.append(asdict(record))

        return BatchResult(
            collected=len(stories),
            already_in_db=len(existing),
            skipped=skipped,
            new_posts=new_posts,
            total_in_db=db.count_posts(),
            recent_avg=db.recent_avg(20),
        )
