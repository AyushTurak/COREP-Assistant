# backend/app/main.py
import logging
from pathlib import Path
import tempfile
from typing import Optional, List, Dict, Any

from fastapi import FastAPI, Request, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, JSONResponse

from .ingest import ingest_pdf
from .indexer import FaissIndexer
from .llm_controller import call_model, PROMPT_TEMPLATE
from .validator import schema_validate, business_checks
from .audit import record_audit

# -----------------------
# Logging
# -----------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("corep-main")

# --------------------------------------------------
# App init
# --------------------------------------------------
app = FastAPI(title="COREP Assistant - backend")

# --------------------------------------------------
# CORS middleware (add early)
# --------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------------------------------
# Explicit OPTIONS handler (extra-safe preflight handling)
# --------------------------------------------------
@app.options("/{path:path}")
async def options_handler(path: str, request: Request):
    origin = request.headers.get("origin", "*")
    ac_headers = request.headers.get("access-control-request-headers", "*")
    return Response(
        status_code=200,
        headers={
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS,PUT,DELETE",
            "Access-Control-Allow-Headers": ac_headers,
            "Access-Control-Allow-Credentials": "true",
        },
    )

# --------------------------------------------------
# Indexer instance
# --------------------------------------------------
INDEX = FaissIndexer()

# --------------------------------------------------
# Bootstrap sample documents at startup
# --------------------------------------------------
def bootstrap_documents():
    docs_dir = Path(__file__).parent.parent / "sample_docs"
    if not docs_dir.exists():
        logger.warning("bootstrap: sample_docs folder not found (%s). Skipping bootstrap.", docs_dir)
        return

    # only bootstrap if index empty (avoid duplicate indexing)
    try:
        ntotal = getattr(INDEX.index, "ntotal", 0)
    except Exception:
        ntotal = 0

    if ntotal and ntotal > 0:
        logger.info("bootstrap: index already contains %s vectors; skipping bootstrap.", ntotal)
        return

    for pdf in sorted(docs_dir.glob("*.pdf")):
        try:
            logger.info("bootstrap: ingesting %s", pdf.name)
            paragraphs = ingest_pdf(pdf, source_id=pdf.stem)
            texts = [p["text"] for p in paragraphs]
            metas = [
                {"paragraph_id": p["paragraph_id"], "source": p["source"], "text": p["text"]}
                for p in paragraphs
            ]
            INDEX.add(texts, metas)
            logger.info("bootstrap: added %d paragraphs from %s", len(paragraphs), pdf.name)
        except Exception as e:
            logger.exception("bootstrap: failed to ingest %s: %s", pdf.name, e)


@app.on_event("startup")
async def on_startup():
    logger.info("Application startup: bootstrapping documents (if any)")
    bootstrap_documents()
    logger.info("Startup complete")

# --------------------------------------------------
# Routes
# --------------------------------------------------
@app.post("/ingest_pdf")
async def ingest(file: UploadFile = File(...), source_id: Optional[str] = None):
    """
    Ingest a PDF via multipart/form-data (field name: file).
    """
    tmp_dir = Path(tempfile.gettempdir())
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_file = tmp_dir / file.filename

    content = await file.read()
    tmp_file.write_bytes(content)

    paragraphs = ingest_pdf(tmp_file, source_id=source_id)
    texts = [p["text"] for p in paragraphs]
    metas = [
        {"paragraph_id": p["paragraph_id"], "source": p["source"], "text": p["text"]}
        for p in paragraphs
    ]

    INDEX.add(texts, metas)
    logger.info("ingest_pdf: added %d paragraphs from %s", len(paragraphs), tmp_file)
    return {"status": "ok", "added": len(paragraphs), "temp_path": str(tmp_file)}


@app.post("/query")
async def query(payload: Dict[str, Any]):
    """
    payload: { query: string, scenario: object, top_k: integer (optional) }
    """
    query_text = payload.get("query")
    scenario = payload.get("scenario", {}) or {}
    try:
        top_k = int(payload.get("top_k", 5))
    except Exception:
        top_k = 5

    if not query_text:
        return JSONResponse({"error": "Missing 'query' in request body."}, status_code=400)

    # Guard: check index exists and has entries
    try:
        ntotal = getattr(INDEX.index, "ntotal", 0)
    except Exception:
        ntotal = 0

    if not ntotal:
        return JSONResponse(
            {"error": "No documents indexed yet. Please POST /ingest_pdf with your PDF(s) first."},
            status_code=400,
        )

    # Run the vector search (protect against index corruption)
    try:
        retrieved = INDEX.search(query_text, top_k=top_k)
    except IndexError as e:
        logger.exception("Index search error: %s", e)
        return JSONResponse({"error": "Indexer metadata out-of-sync. Re-ingest documents or restart server."}, status_code=500)
    except Exception as e:
        logger.exception("Index search unexpected error: %s", e)
        return JSONResponse({"error": f"Indexer error: {e}"}, status_code=500)

    if not retrieved:
        return JSONResponse(
            {"error": "No relevant regulatory paragraphs found for the query. Try ingesting more documents or changing the query."},
            status_code=404,
        )

    paragraphs = [
        {
            "paragraph_id": r["meta"].get("paragraph_id"),
            "text": r["meta"].get("text", ""),
            "score": r.get("score", 0),
        }
        for r in retrieved
    ]

    schema_path = Path(__file__).parent / "schemas" / "own_funds_schema.json"
    if not schema_path.exists():
        return JSONResponse({"error": f"Schema file not found: {schema_path}"}, status_code=500)
    schema_text = schema_path.read_text()

    # Call LLM (note: call_model may return dict with _error or a valid schema)
    try:
        llm_out = call_model(scenario, paragraphs, schema_text)
    except Exception as e:
        logger.exception("LLM call failed: %s", e)
        llm_out = {"_raw": None, "_error": f"LLM call failed: {e}"}

    # If model produced an error-like dict, return helpful payload (and still audit)
    if isinstance(llm_out, dict) and llm_out.get("_error"):
        ok = False
        schema_errs = [llm_out["_error"]]
        flags = business_checks({})  # minimal checks
        audit = record_audit(query_text, scenario, paragraphs, PROMPT_TEMPLATE[:2000], llm_out, flags)
        return {
            "retrieved": paragraphs,
            "llm_out": llm_out,
            "schema_ok": ok,
            "schema_errs": schema_errs,
            "flags": flags,
            "audit_id": audit.get("ts"),
        }

    # Validate schema and run business checks
    ok, schema_errs = schema_validate(llm_out)
    flags = business_checks(llm_out)
    audit = record_audit(query_text, scenario, paragraphs, PROMPT_TEMPLATE[:2000], llm_out, flags)

    return {
        "retrieved": paragraphs,
        "llm_out": llm_out,
        "schema_ok": ok,
        "schema_errs": schema_errs,
        "flags": flags,
        "audit_id": audit.get("ts"),
    }
