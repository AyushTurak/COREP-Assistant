# indexer.py — create embeddings and store FAISS index + metadata
import os
import json
import numpy as np
from sentence_transformers import SentenceTransformer
import faiss

MODEL_NAME = os.environ.get(
    'EMBED_MODEL',
    'sentence-transformers/all-MiniLM-L6-v2'
)
EMB_DIM = 384  # for all-MiniLM-L6-v2


class FaissIndexer:
    def __init__(self, dim=EMB_DIM, index_path='faiss.index', meta_path='meta.json'):
        self.dim = dim
        self.index_path = index_path
        self.meta_path = meta_path
        self.model = SentenceTransformer(MODEL_NAME)
        self.index = faiss.IndexFlatIP(dim)
        self.metadata = []

    def add(self, texts, metas):
        embs = self.model.encode(
            texts,
            show_progress_bar=True,
            convert_to_numpy=True
        )

        # normalize for inner product similarity
        faiss.normalize_L2(embs)

        self.index.add(embs)
        self.metadata.extend(metas)
        self._save()

    def _save(self):
        faiss.write_index(self.index, self.index_path)
        with open(self.meta_path, 'w') as f:
            json.dump(self.metadata, f, indent=2)

    def search(self, query, top_k=5):
        # quick guard: no index built yet
        try:
            ntotal = self.index.ntotal
        except Exception:
            ntotal = 0

        if ntotal == 0:
            return []

        q_emb = self.model.encode([query], convert_to_numpy=True)
        faiss.normalize_L2(q_emb)

        D, I = self.index.search(q_emb, top_k)

        results = []
        # I is shape (1, top_k), D is shape (1, top_k)
        for idx, score in zip(I[0], D[0]):
            # FAISS sometimes returns -1 for missing results; skip invalid indices
            try:
                idx = int(idx)
            except Exception:
                continue

            if idx < 0 or idx >= len(self.metadata):
                continue

            meta = self.metadata[idx]
            results.append({
                'meta': meta,
                'score': float(score)
            })

        return results
