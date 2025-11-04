import os
import json
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

def build_index(chunks, metadatas, index_dir):
    """Generate embeddings and build FAISS index."""
    model = SentenceTransformer("all-MiniLM-L6-v2")
    embeddings = model.encode(chunks, show_progress_bar=True, batch_size=32, normalize_embeddings=True)
    dim = embeddings.shape[1]

    index = faiss.IndexFlatIP(dim)
    index.add(np.array(embeddings, dtype=np.float32))

    os.makedirs(index_dir, exist_ok=True)
    faiss.write_index(index, os.path.join(index_dir, "transfi_index.faiss"))
    with open(os.path.join(index_dir, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump(metadatas, f, indent=2, ensure_ascii=False)

    return len(chunks), embeddings.shape[0]
    

def load_index(index_dir):
    """Load FAISS index and metadata."""
    index = faiss.read_index(os.path.join(index_dir, "transfi_index.faiss"))
    with open(os.path.join(index_dir, "metadata.json"), "r", encoding="utf-8") as f:
        metadatas = json.load(f)
    return index, metadatas


def retrieve_similar_chunks(query, top_k, index, metadatas):
    """Retrieve top-k relevant chunks for a given query."""
    model = SentenceTransformer("all-MiniLM-L6-v2")
    query_emb = model.encode([query], normalize_embeddings=True)
    scores, indices = index.search(np.array(query_emb, dtype=np.float32), top_k)
    results = []
    for i, score in zip(indices[0], scores[0]):
        if 0 <= i < len(metadatas):
            results.append({
                "chunk_id": int(i),
                "score": float(score),
                "source": metadatas[i]["source"]
            })
    return results
