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
- [ ] **Fase 2** — Pipeline de análise de sentimento + persistência no Postgres
- [ ] **Fase 3** — Backend FastAPI + WebSocket + loop de polling
- [ ] **Fase 4** — Dashboard Next.js (gráficos + lista ao vivo)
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

# 4. Rodar o coletor
python -m app.fetch_posts
```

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
