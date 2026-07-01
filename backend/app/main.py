"""API FastAPI — Fase 3.

Componentes:
  - Loop de polling em background (asyncio) que roda o pipeline a cada
    POLL_INTERVAL_SECONDS e faz broadcast dos posts novos via WebSocket.
  - WS  /ws     → cliente conecta, recebe um snapshot inicial e depois cada
                  lote de posts novos em tempo real.
  - GET /posts  → histórico paginado.
  - GET /stats  → total, média de sentimento e contagem por categoria.

Rodar:
    cd backend
    source .venv/bin/activate
    uvicorn app.main:app --reload
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .db import Database
from .pipeline import process_batch


# ─────────────────────────────────────────────────────────────────────
# Gerenciador de conexões WebSocket
# ─────────────────────────────────────────────────────────────────────
class ConnectionManager:
    def __init__(self) -> None:
        self.active: set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.active.add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self.active.discard(ws)

    async def broadcast(self, message: dict) -> None:
        """Envia `message` (JSON) a todos os clientes; remove os que caíram."""
        dead: list[WebSocket] = []
        for ws in list(self.active):
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


# ─────────────────────────────────────────────────────────────────────
# Loop de polling em background
# ─────────────────────────────────────────────────────────────────────
async def polling_loop() -> None:
    settings = get_settings()
    interval = settings.poll_interval_seconds
    threshold = settings.sentiment_threshold

    # Estado do alerta entre ciclos: só disparamos no cruzamento normal → alerta.
    alert_active = False

    while True:
        try:
            # process_batch é bloqueante (requests + OpenAI + SQLite) → thread.
            result = await asyncio.to_thread(process_batch)
            if result.new_posts:
                below = result.recent_avg < threshold
                # Dispara o alerta apenas na transição de normal para abaixo do limite.
                fire_alert = below and not alert_active
                alert_active = below

                await manager.broadcast(
                    {
                        "type": "new_posts",
                        "posts": result.new_posts,
                        "recent_avg": round(result.recent_avg, 4),
                        "alert": fire_alert,
                    }
                )
                print(
                    f"[polling] {len(result.new_posts)} novos · recent_avg="
                    f"{result.recent_avg:.3f} · alert={fire_alert}"
                )
        except Exception as exc:  # nunca deixa o loop morrer por um erro pontual
            print(f"[polling] erro ignorado: {exc}")

        await asyncio.sleep(interval)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Garante que a tabela existe antes de servir requisições.
    with Database() as db:
        db.init_db()
    task = asyncio.create_task(polling_loop())
    print("[startup] loop de polling iniciado")
    try:
        yield
    finally:
        task.cancel()
        print("[shutdown] loop de polling encerrado")


app = FastAPI(title="Sentiment Dashboard API", version="0.3.0", lifespan=lifespan)

# CORS: em produção restringe ao FRONTEND_URL (Vercel) + localhost; em dev,
# sem FRONTEND_URL definido, libera geral para facilitar.
_frontend_url = get_settings().frontend_url
_allowed_origins = (
    [_frontend_url, "http://localhost:3000"] if _frontend_url else ["*"]
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────────────────────────────────────────────────────
# Endpoints REST (funções sync → rodam no threadpool do FastAPI)
# ─────────────────────────────────────────────────────────────────────
@app.get("/")
def root() -> dict:
    return {"status": "ok", "service": "sentiment-dashboard", "version": "0.3.0"}


@app.get("/posts")
def get_posts(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict:
    with Database() as db:
        posts = db.get_posts(limit=limit, offset=offset)
        total = db.count_posts()
    return {"total": total, "limit": limit, "offset": offset, "posts": posts}


@app.get("/stats")
def get_stats() -> dict:
    with Database() as db:
        return db.get_stats()


# ─────────────────────────────────────────────────────────────────────
# WebSocket
# ─────────────────────────────────────────────────────────────────────
def _snapshot() -> dict:
    """Estado atual (posts recentes + stats + estado do alerta) enviado ao conectar."""
    threshold = get_settings().sentiment_threshold
    with Database() as db:
        recent_avg = db.recent_avg(20)
        return {
            "type": "snapshot",
            "posts": db.get_posts(limit=50, offset=0),
            "stats": db.get_stats(),
            "threshold": threshold,
            "recent_avg": round(recent_avg, 4),
            "alert_active": recent_avg < threshold,
        }


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket) -> None:
    await manager.connect(ws)
    try:
        # Snapshot inicial para o cliente já renderizar algo na conexão.
        await ws.send_json(await asyncio.to_thread(_snapshot))
        # Mantém a conexão viva; ignoramos o que o cliente enviar.
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(ws)
    except Exception:
        manager.disconnect(ws)
