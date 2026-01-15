import os
import requests

def _base_url() -> str:
    return os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")

def embed_texts(texts: list[str], model: str | None = None) -> list[list[float]]:
    """
    Ollama embeddings:
    POST /api/embed  { model, input:[...] }
    """
    model_name = model or os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
    url = f"{_base_url()}/api/embed"

    resp = requests.post(url, json={"model": model_name, "input": texts}, timeout=180)
    resp.raise_for_status()
    data = resp.json()
    return data["embeddings"]
