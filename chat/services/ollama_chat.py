import os
import json
import requests
import asyncio
import threading
from typing import AsyncIterator

def _base_url() -> str:
    return os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")

def stream_chat(prompt: str, model: str | None = None):
    """
    Yields tokens/parts from Ollama /api/generate streaming.
    Ollama streams JSON lines with 'response' chunks.
    """
    model_name = model or os.getenv("OLLAMA_CHAT_MODEL", "llama3.2:1b")
    url = f"{_base_url()}/api/generate"

    with requests.post(
        url,
        json={
  "model": model_name,
  "prompt": prompt,
  "stream": True,
  "options": {"temperature": 0}
},

        stream=True,
        timeout=300,
    ) as r:
        r.raise_for_status()
        for line in r.iter_lines(decode_unicode=True):
            if not line:
                continue
            obj = json.loads(line)
            if "response" in obj:
                yield obj["response"]
            if obj.get("done"):
                break
            
async def stream_chat_async(prompt: str, model: str | None = None) -> AsyncIterator[str]:
    """
    Async wrapper around stream_chat() so Channels can send tokens in real-time.
    """
    loop = asyncio.get_running_loop()
    q: asyncio.Queue = asyncio.Queue()
    sentinel = object()

    def worker():
        try:
            for tok in stream_chat(prompt, model=model):
                loop.call_soon_threadsafe(q.put_nowait, tok)
        except Exception as e:
            loop.call_soon_threadsafe(q.put_nowait, e)
        finally:
            loop.call_soon_threadsafe(q.put_nowait, sentinel)

    threading.Thread(target=worker, daemon=True).start()

    while True:
        item = await q.get()
        if item is sentinel:
            break
        if isinstance(item, Exception):
            raise item
        yield item
def chat_complete(prompt: str, model: str | None = None) -> str:
    """
    Non-stream call to Ollama /api/generate, returns full text.
    We'll validate then stream ourselves (safe).
    """
    model_name = model or os.getenv("OLLAMA_CHAT_MODEL", "llama3.2:1b")
    url = f"{_base_url()}/api/generate"
    r = requests.post(
        url,
        json={
            "model": model_name,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0},
        },
        timeout=300,
    )
    r.raise_for_status()
    obj = r.json()
    return (obj.get("response") or "").strip()
