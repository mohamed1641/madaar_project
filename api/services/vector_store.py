import json
from pathlib import Path

import numpy as np
import faiss

from .ollama_client import embed_texts

BATCH_SIZE = 64

def _embed_batches(texts: list[str]) -> np.ndarray:
    all_vecs: list[list[float]] = []
    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i:i + BATCH_SIZE]
        vecs = embed_texts(batch)
        all_vecs.extend(vecs)
    return np.array(all_vecs, dtype="float32")

def build_and_save_index(user_dir: Path, chunks: list[str]) -> dict:
    user_dir.mkdir(parents=True, exist_ok=True)

    vectors = _embed_batches(chunks)
    if vectors.size == 0:
        raise ValueError("No vectors created")

    dim = vectors.shape[1]
    # Normalize vectors then use Inner Product = Cosine similarity
    faiss.normalize_L2(vectors)
    index = faiss.IndexFlatIP(dim)
    index.add(vectors)


    faiss.write_index(index, str(user_dir / "index.faiss"))
    (user_dir / "chunks.json").write_text(
        json.dumps({"chunks": chunks}, ensure_ascii=False),
        encoding="utf-8",
    )

    return {"dim": dim, "count": len(chunks)}
