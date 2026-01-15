# chat/services/retriever.py
import json
from pathlib import Path

import faiss
import numpy as np
from django.conf import settings

from api.services.ollama_client import embed_texts

TOP_K = 6

def _load_user_store(user_id: int):
    user_dir = Path(settings.RAG_DATA_DIR) / f"user_{user_id}"
    index_path = user_dir / "index.faiss"
    chunks_path = user_dir / "chunks.json"

    if not index_path.exists() or not chunks_path.exists():
        return None, None

    index = faiss.read_index(str(index_path))
    chunks = json.loads(chunks_path.read_text(encoding="utf-8"))["chunks"]
    return index, chunks

def retrieve_context(user_id: int, query: str, top_k: int = TOP_K):
    """
    Returns: (context, best_sim, second_sim)
    With IndexFlatIP + normalized vectors => cosine similarity (higher is better).
    """
    index, chunks = _load_user_store(user_id)
    if index is None:
        return "", None, None

    q_vec = np.array(embed_texts([query])[0], dtype="float32")[None, :]
    faiss.normalize_L2(q_vec)

    sims, indices = index.search(q_vec, top_k)

    picked = []
    for idx in indices[0]:
        idx = int(idx)
        if 0 <= idx < len(chunks):
            picked.append(f"[chunk {idx}]\n{chunks[idx]}")

    if not picked:
        return "", None, None

    best_sim = float(sims[0][0])
    second_sim = float(sims[0][1]) if top_k > 1 else None
    context = "\n\n---\n\n".join(picked)

    return context, best_sim, second_sim
