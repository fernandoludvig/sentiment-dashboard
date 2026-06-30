"""Classificação de sentimento via OpenAI (gpt-4o-mini).

`classify_sentiment(text)` retorna um dict {"sentiment": ..., "score": ...}:
  - sentiment: "positivo" | "neutro" | "negativo"
  - score: float de -1.0 (muito negativo) a 1.0 (muito positivo)
"""

from __future__ import annotations

import json

from .config import get_settings

_MODEL = "gpt-4o-mini"
_VALID = {"positivo", "neutro", "negativo"}

_SYSTEM_PROMPT = (
    "Você é um classificador de sentimento de títulos de notícias de tecnologia. "
    "Classifique o texto em exatamente um de: 'positivo', 'neutro', 'negativo'. "
    "Atribua também um score numérico de -1.0 (muito negativo) a 1.0 (muito positivo), "
    "coerente com a categoria. "
    'Responda APENAS em JSON, no formato: {"sentiment": "positivo|neutro|negativo", "score": number}.'
)

_client = None


class SentimentError(Exception):
    """Erro tratável ao classificar sentimento."""


def _get_client():
    global _client
    if _client is None:
        api_key = get_settings().openai_api_key
        if not api_key or api_key.startswith("sua_"):
            raise SentimentError(
                "OPENAI_API_KEY não configurada. Defina-a no arquivo backend/.env."
            )
        from openai import OpenAI

        _client = OpenAI(api_key=api_key)
    return _client


def _clamp(value: float) -> float:
    return max(-1.0, min(1.0, value))


def classify_sentiment(text: str) -> dict:
    """Classifica `text` e retorna {"sentiment": str, "score": float}."""
    if not text or not text.strip():
        return {"sentiment": "neutro", "score": 0.0}

    client = _get_client()

    try:
        response = client.chat.completions.create(
            model=_MODEL,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
        )
        raw = response.choices[0].message.content or "{}"
        data = json.loads(raw)
    except SentimentError:
        raise
    except Exception as exc:  # erros de rede/API/parse → mensagem clara
        raise SentimentError(f"Falha ao classificar sentimento: {exc}") from None

    sentiment = str(data.get("sentiment", "")).strip().lower()
    if sentiment not in _VALID:
        sentiment = "neutro"

    try:
        score = _clamp(float(data.get("score", 0.0)))
    except (TypeError, ValueError):
        score = 0.0

    return {"sentiment": sentiment, "score": score}
