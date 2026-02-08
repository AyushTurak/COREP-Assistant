# audit.py — append audit records to a local JSON log
import json
import time
from pathlib import Path

LOG = Path(__file__).parent / 'data' / 'audit_log.json'


def record_audit(query, scenario, retrieved, prompt, llm_response, validation_flags):
    LOG.parent.mkdir(exist_ok=True)

    rec = {
        'ts': time.time(),
        'query': query,
        'scenario': scenario,
        'retrieved': retrieved,
        'prompt': prompt[:2000],
        'llm_raw': llm_response,
        'validation': validation_flags
    }

    try:
        data = json.loads(LOG.read_text())
    except Exception:
        data = []

    data.append(rec)
    LOG.write_text(json.dumps(data, indent=2))

    return rec
