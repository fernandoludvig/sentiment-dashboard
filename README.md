# Sentiment Dashboard

Dashboard que monitora as últimas stories do **Hacker News** em tempo "real",
analisa o sentimento de cada story nova com IA e exibe os dados em gráficos
animados via WebSocket.

> **Nota sobre a fonte de dados:** o plano original usava o Reddit (r/technology),
> mas o Reddit bloqueia (HTTP 403) todo acesso não-autenticado ao seu conteúdo
> (`.json`, RSS, `api.reddit.com`) e a criação de app para OAuth estava travada
> por reCAPTCHA. Trocamos para a **API pública do Hacker News (Algolia)**, que é
> gratuita, sem autenticação e um ótimo feed de tecnologia. A arquitetura do
> projeto permanece a mesma — só o coletor muda.

## Arquitetura (visão geral)

```
Hacker News API (Algolia, polling 30-60s)
  → Backend detecta stories novas
  → Classifica sentimento via OpenAI API
  → Salva no PostgreSQL
  → Notifica frontend via WebSocket
  → Dashboard atualiza gráfico ao vivo + lista de stories recentes
  → Alerta visual se sentimento médio cair abaixo de um threshold
```

## Stack

| Camada    | Tecnologia                                        |
|-----------|---------------------------------------------------|
| Backend   | FastAPI (Python 3.13) + WebSocket                 |
| Coleta    | API pública do Hacker News / Algolia (requests)   |
| IA        | OpenAI API (gpt-4o-mini)                          |
| Banco     | PostgreSQL (Supabase / Neon)                      |
| Frontend  | Next.js 14 + Tailwind + Chart.js                  |

## Roadmap (fases)

- [x] **Fase 1** — Setup do projeto + coleta do Hacker News (script de console)
- [x] **Fase 2** — Pipeline de análise de sentimento + persistência (SQLite/Postgres)
- [x] **Fase 3** — Backend FastAPI + WebSocket + loop de polling
- [x] **Fase 4** — Dashboard Next.js (gráficos + lista ao vivo)
- [ ] **Fase 5** — Sistema de alerta (threshold configurável)
- [ ] **Fase 6** — Deploy (Vercel + Render + Supabase/Neon)

## Estrutura

```
sentiment-dashboard/
├── backend/          # API Python (FastAPI nas próximas fases)
│   ├── app/          # código da aplicação
│   ├── .env.example  # template de configuração
│   └── requirements.txt
└── frontend/         # Next.js (Fase 4)
```

## Setup do backend (Fase 1)

```bash
cd backend

# 1. Criar e ativar o ambiente virtual
python3 -m venv .venv
source .venv/bin/activate

# 2. Instalar dependências
pip install -r requirements.txt

# 3. (Opcional) Ajustar configuração
cp .env.example .env
#   O .env só guarda config (filtro de busca, limite, intervalo) — NÃO precisa
#   de credenciais. Funciona com os valores padrão mesmo sem editar.

# 4. Rodar o coletor único (Fase 1)
python -m app.fetch_posts

# 5. Processar 1 lote: coletar + classificar + salvar (Fase 2)
#    Requer OPENAI_API_KEY no .env
python -m app.process_posts

# 6. Subir a API com polling em background + WebSocket (Fase 3)
uvicorn app.main:app --reload
```

## API (Fase 3)

Com `uvicorn app.main:app --reload` no ar (porta 8000):

| Método | Rota      | Descrição                                                     |
|--------|-----------|--------------------------------------------------------------|
| GET    | `/`       | health check                                                 |
| GET    | `/posts`  | histórico paginado (`?limit=50&offset=0`)                    |
| GET    | `/stats`  | total, média de `sentiment_score` e contagem por categoria   |
| WS     | `/ws`     | snapshot inicial + broadcast de posts novos em tempo real    |

Um **loop em background** roda o pipeline a cada `POLL_INTERVAL_SECONDS`: coleta
stories novas do HN, classifica o sentimento, salva no banco e faz **broadcast**
via WebSocket para todos os clientes conectados.

Formato das mensagens do WebSocket:

```jsonc
// ao conectar:
{ "type": "snapshot",  "posts": [ ...50 mais recentes... ], "stats": { ... } }
// quando chegam posts novos:
{ "type": "new_posts", "posts": [ ...só os novos, já classificados... ] }
```

## Frontend / Dashboard (Fase 4)

Next.js 14 (App Router) + Tailwind + Chart.js. Consome o WebSocket do backend e
mostra, ao vivo:

- **Gráfico de área** (Chart.js) do sentimento médio ao longo do tempo (eixo Y de -1 a 1)
- **Cartões** de total, sentimento médio, positivos e negativos
- **Lista de posts** recentes com badge colorido por sentimento (🟢 positivo, ⚪ neutro, 🔴 negativo)
- **Indicador "ao vivo"** (ponto pulsante) + contador de posts processados na sessão

```bash
cd frontend
npm install
npm run dev            # http://localhost:3000
```

Por padrão conecta em `ws://localhost:8000/ws`. Para apontar para outro backend,
crie `frontend/.env.local` com:

```
NEXT_PUBLIC_WS_URL=ws://seu-backend:8000/ws
```

> Rode o backend (`uvicorn app.main:app --reload`) **antes** do frontend para o
> dashboard já receber o snapshot inicial ao conectar.

## Coleta do Hacker News (sem credenciais)

Esta fase usa a **API pública do Algolia** para o Hacker News:

```
https://hn.algolia.com/api/v1/search_by_date?tags=story&hitsPerPage={N}
```

Não é preciso criar app nem gerar token. Opcionalmente, defina `HN_QUERY` no
`.env` para filtrar por palavra-chave (vazio = stories mais recentes).

Cada story coletada traz: `id` (objectID, usado p/ evitar duplicados na Fase 2),
`title`, `author`, `score` (points), `num_comments`, `url`, `permalink` e
`created_utc`.

> ⚠️ O arquivo `.env` **nunca** é versionado (já está no `.gitignore`).
