# create_sample_index.py
from app.indexer import FaissIndexer
import json

# Two tiny sample paragraphs to emulate PRA rules
sample_paragraphs = [
    {
        "paragraph_id": "PRA:OwnFunds.1",
        "text": "Common Equity Tier 1 capital (CET1) consists of ordinary shares, retained earnings and other eligible items."
    },
    {
        "paragraph_id": "PRA:OwnFunds.2",
        "text": "Total own funds is the sum of CET1, Additional Tier 1 (AT1) and Tier 2 instruments."
    }
]

if __name__ == "__main__":
    texts = [p["text"] for p in sample_paragraphs]
    metas = [{"paragraph_id": p["paragraph_id"], "text": p["text"], "source": "sample"} for p in sample_paragraphs]

    idx = FaissIndexer()         # this will create model + index files if not present
    idx.add(texts, metas)
    print("Added sample paragraphs. Index size:", idx.index.ntotal)
