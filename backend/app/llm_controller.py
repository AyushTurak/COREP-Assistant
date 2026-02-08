# backend/app/llm_controller.py
import os
import openai
import json
from pathlib import Path
from typing import List, Dict, Any

# Read API key from environment (safe)
openai.api_key = os.getenv("OPENAI_API_KEY")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

PROMPT_TEMPLATE = """
You are RegulatoryAssistant.

Context: the following regulatory paragraphs are provided as authoritative sources.
Each paragraph includes an id. Use ONLY these paragraphs and the scenario facts
to populate the provided JSON schema.

Scenario JSON:
{scenario}

Retrieved paragraphs:
{paragraphs}

JSON Schema:
{schema}

Task:
- Populate each schema field you can.
- For each field include: value, source_paragraphs (list of paragraph_id strings),
  confidence (high/medium/low), rationale (max 2 sentences).
- If you cannot determine a required field, set it to null and explain in rationale.
- Output valid JSON only. Do NOT include any other text.
"""

def _mock_response(scenario: Dict[str, Any], paragraphs: List[Dict[str,Any]]) -> Dict[str, Any]:
    """Deterministic mock used when no API key is present (safe for demos)."""
    ordinary = int(scenario.get("ordinary_shares", 0) or 0)
    retained = int(scenario.get("retained_earnings", 0) or 0)
    at1 = int(scenario.get("at1_capital", 0) or 0)
    tier2 = int(scenario.get("tier2_capital", 0) or 0)

    cet1 = ordinary + retained
    tier1 = cet1 + at1
    own = cet1 + at1 + tier2

    return {
        "reporting_template": "own_funds_v1",
        "reporting_date": scenario.get("reporting_date", None),
        "institution": {
            "name": scenario.get("institution_name", None),
            "lei": scenario.get("lei", None)
        },
        "fields": {
            "total_cet1": {
                "value": cet1,
                "unit": "GBP",
                "source_paragraphs": [p.get("paragraph_id") for p in paragraphs[:1]],
                "confidence": "high",
                "rationale": "CET1 computed as ordinary shares + retained earnings (mock logic)."
            },
            "total_tier1": {
                "value": tier1,
                "unit": "GBP",
                "source_paragraphs": [p.get("paragraph_id") for p in paragraphs[:1]],
                "confidence": "high" if at1 > 0 else "medium",
                "rationale": "Tier 1 = CET1 + AT1. AT1 assumed zero if not provided."
            },
            "total_tier2": {
                "value": tier2 or None,
                "unit": "GBP",
                "source_paragraphs": [p.get("paragraph_id") for p in paragraphs[:2]],
                "confidence": "low" if not tier2 else "high",
                "rationale": "Tier 2 instruments not provided in scenario." if not tier2 else "Provided in scenario."
            },
            "total_own_funds": {
                "value": own,
                "unit": "GBP",
                "source_paragraphs": [p.get("paragraph_id") for p in paragraphs[:2]],
                "confidence": "medium",
                "rationale": "Total own funds = CET1 + AT1 + Tier2. Mock assumed AT1/Tier2 from scenario if provided."
            }
        }
    }

def call_model(scenario, paragraphs, schema_text, temperature=0.0):
    # If no API key → mock
    if not openai.api_key:
        print("LLM: no API key, using mock")
        return _mock_response(scenario, paragraphs)

    prompt = PROMPT_TEMPLATE.format(
        scenario=json.dumps(scenario),
        paragraphs="\n\n".join(
            [f"{p['paragraph_id']}: {p.get('text','')}" for p in paragraphs]
        ),
        schema=schema_text
    )

    try:
        resp = openai.ChatCompletion.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=1200
        )

        text = resp["choices"][0]["message"]["content"]

        try:
            return json.loads(text)
        except Exception:
            print("LLM: invalid JSON, using mock")
            return _mock_response(scenario, paragraphs)

    except Exception as e:
        print(f"LLM error ({e}), using mock")
        return _mock_response(scenario, paragraphs)
