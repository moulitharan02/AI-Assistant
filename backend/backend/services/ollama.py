from __future__ import annotations

import json
from dataclasses import dataclass

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential


@dataclass(frozen=True)
class OllamaConfig:
    base_url: str
    model: str
    embed_model: str


class OllamaClient:
    def __init__(self, cfg: OllamaConfig):
        self._cfg = cfg
        self._client = httpx.Client(base_url=cfg.base_url, timeout=30.0)

    def close(self) -> None:
        self._client.close()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=0.5, min=0.5, max=4))
    def generate_json(self, prompt: str, *, system: str | None = None) -> dict:
        payload = {
            "model": self._cfg.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
        }
        if system:
            payload["system"] = system

        r = self._client.post("/api/generate", json=payload)
        r.raise_for_status()
        data = r.json()
        # Ollama returns {"response": "..."} in JSON mode too
        raw = data.get("response", "").strip()
        if not raw:
            return {}
        try:
            return json.loads(raw)
        except Exception:
            return {"_raw": raw}

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=0.5, min=0.5, max=4))
    def embed(self, text: str) -> list[float]:
        payload = {"model": self._cfg.embed_model, "input": text}
        r = self._client.post("/api/embed", json=payload)
        r.raise_for_status()
        data = r.json()
        emb = data.get("embeddings")
        if isinstance(emb, list) and emb and isinstance(emb[0], list):
            return [float(x) for x in emb[0]]
        if isinstance(emb, list) and emb and isinstance(emb[0], (int, float)):
            return [float(x) for x in emb]
        return []

