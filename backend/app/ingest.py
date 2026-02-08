# ingest.py
import json
from pathlib import Path
from PyPDF2 import PdfReader

OUT = Path(__file__).parent / "data" / "paragraphs.json"


def extract_text_from_pdf(path: Path) -> str:
    reader = PdfReader(path)
    pages = []
    for p in reader.pages:
        text = p.extract_text()
        if text:
            pages.append(text)
    return "\n\n".join(pages)


def chunk_text(text: str, chunk_size=600, overlap=100):
    if not text.strip():
        return []

    words = text.split()
    chunks = []
    i = 0

    while i < len(words):
        chunk = " ".join(words[i:i + chunk_size]).strip()
        if chunk:
            chunks.append(chunk)
        i += max(1, chunk_size - overlap)

    return chunks


def ingest_pdf(path: Path, source_id: str | None = None):
    text = extract_text_from_pdf(path)
    chunks = chunk_text(text)

    out = []
    base_id = source_id or path.stem

    for i, c in enumerate(chunks, start=1):
        out.append({
            "paragraph_id": f"{base_id}::p{i}",
            "source": str(path),
            "text": c
        })

    return out


if __name__ == "__main__":
    src = Path.cwd() / "sample_docs"
    paragraphs = []

    for pdf in src.glob("*.pdf"):
        paragraphs.extend(ingest_pdf(pdf))

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(paragraphs, indent=2))

    print(f"Wrote {len(paragraphs)} paragraphs to {OUT}")
