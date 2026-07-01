"""Camada de banco de dados — SQL puro, compatível com SQLite e Postgres.

A escolha do backend é feita pelo esquema do DATABASE_URL:
  - sqlite:///arquivo.db          → usa o módulo `sqlite3` (stdlib), bom p/ dev local
  - postgresql://user:pass@host/db → usa `psycopg2`, usado no deploy

O mesmo schema e as mesmas queries servem para os dois; a única diferença
tratada aqui é o placeholder de parâmetros (`?` no SQLite, `%s` no Postgres) e
a sintaxe de "inserir ignorando duplicado".
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Iterable

from .config import get_settings

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS posts (
    id              TEXT PRIMARY KEY,
    title           TEXT NOT NULL,
    author          TEXT,
    score           INTEGER,
    num_comments    INTEGER,
    url             TEXT,
    permalink       TEXT,
    created_utc     REAL,
    sentiment       TEXT,
    sentiment_score REAL,
    processed_at    TEXT
)
"""

# Ordem das colunas usada nos INSERTs.
_COLUMNS = [
    "id",
    "title",
    "author",
    "score",
    "num_comments",
    "url",
    "permalink",
    "created_utc",
    "sentiment",
    "sentiment_score",
    "processed_at",
]


@dataclass(frozen=True)
class PostRecord:
    """Uma story já classificada, pronta para persistir."""

    id: str
    title: str
    author: str
    score: int
    num_comments: int
    url: str
    permalink: str
    created_utc: float
    sentiment: str
    sentiment_score: float
    processed_at: str


class Database:
    def __init__(self) -> None:
        url = get_settings().database_url
        self.is_sqlite = url.startswith("sqlite")
        self.placeholder = "?" if self.is_sqlite else "%s"

        if self.is_sqlite:
            import sqlite3

            # "sqlite:///sentiment.db" -> "sentiment.db" (caminho relativo ao cwd)
            path = url.split("///", 1)[1] if "///" in url else url.split(":", 1)[1]
            self.conn = sqlite3.connect(path or ":memory:")
        else:
            import psycopg2

            self.conn = psycopg2.connect(url)

    # ── ciclo de vida ────────────────────────────────────────────────
    def init_db(self) -> None:
        """Cria a tabela `posts` caso ainda não exista."""
        cur = self.conn.cursor()
        cur.execute(_CREATE_TABLE)
        self.conn.commit()
        cur.close()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "Database":
        return self

    def __exit__(self, *_exc: Any) -> None:
        self.close()

    # ── idempotência ─────────────────────────────────────────────────
    def existing_ids(self, ids: Iterable[str]) -> set[str]:
        """Retorna, dentre `ids`, quais já existem na tabela."""
        ids = list(ids)
        if not ids:
            return set()
        marks = ",".join(self.placeholder for _ in ids)
        cur = self.conn.cursor()
        cur.execute(f"SELECT id FROM posts WHERE id IN ({marks})", ids)
        found = {row[0] for row in cur.fetchall()}
        cur.close()
        return found

    # ── escrita ──────────────────────────────────────────────────────
    def insert_post(self, record: PostRecord) -> bool:
        """Insere um post. Retorna False se o id já existia (não duplica)."""
        data = asdict(record)
        cols = ",".join(_COLUMNS)
        marks = ",".join(self.placeholder for _ in _COLUMNS)
        values = [data[c] for c in _COLUMNS]

        # "inserir ignorando duplicado" — defesa extra além do filtro prévio.
        if self.is_sqlite:
            sql = f"INSERT OR IGNORE INTO posts ({cols}) VALUES ({marks})"
        else:
            sql = f"INSERT INTO posts ({cols}) VALUES ({marks}) ON CONFLICT (id) DO NOTHING"

        cur = self.conn.cursor()
        cur.execute(sql, values)
        inserted = cur.rowcount > 0
        self.conn.commit()
        cur.close()
        return inserted

    def count_posts(self) -> int:
        cur = self.conn.cursor()
        cur.execute("SELECT COUNT(*) FROM posts")
        n = cur.fetchone()[0]
        cur.close()
        return int(n)

    # ── leitura (API REST — Fase 3) ──────────────────────────────────
    def get_posts(self, limit: int = 50, offset: int = 0) -> list[dict]:
        """Retorna posts mais recentes primeiro, com paginação simples."""
        cols = ",".join(_COLUMNS)
        cur = self.conn.cursor()
        cur.execute(
            f"SELECT {cols} FROM posts ORDER BY created_utc DESC "
            f"LIMIT {self.placeholder} OFFSET {self.placeholder}",
            [limit, offset],
        )
        rows = cur.fetchall()
        cur.close()
        return [dict(zip(_COLUMNS, row)) for row in rows]

    def recent_avg(self, n: int = 20) -> float:
        """Média do sentiment_score dos `n` posts mais recentes (0.0 se vazio)."""
        cur = self.conn.cursor()
        cur.execute(
            f"SELECT AVG(s) FROM ("
            f"SELECT sentiment_score AS s FROM posts "
            f"ORDER BY created_utc DESC LIMIT {self.placeholder}) t",
            [n],
        )
        val = cur.fetchone()[0]
        cur.close()
        return float(val) if val is not None else 0.0

    def get_stats(self) -> dict:
        """Total, média do sentiment_score e contagem por categoria."""
        cur = self.conn.cursor()
        cur.execute("SELECT COUNT(*), AVG(sentiment_score) FROM posts")
        total, avg = cur.fetchone()
        cur.execute("SELECT sentiment, COUNT(*) FROM posts GROUP BY sentiment")
        by = {row[0]: int(row[1]) for row in cur.fetchall()}
        cur.close()
        return {
            "total": int(total or 0),
            "avg_sentiment_score": round(float(avg), 4) if avg is not None else 0.0,
            "by_sentiment": {
                "positivo": by.get("positivo", 0),
                "neutro": by.get("neutro", 0),
                "negativo": by.get("negativo", 0),
            },
        }
