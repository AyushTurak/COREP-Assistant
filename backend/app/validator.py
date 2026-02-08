# validator.py — JSON Schema + business checks
import json
from pathlib import Path
from jsonschema import validate, ValidationError


SCHEMA_PATH = Path(__file__).parent / 'schemas' / 'own_funds_schema.json'
SCHEMA = json.loads(open(SCHEMA_PATH).read())


def schema_validate(payload):
    try:
        validate(instance=payload, schema=SCHEMA)
        return True, []
    except ValidationError as e:
        return False, [str(e)]


# small business rule examples

def business_checks(payload):
    flags = []

    fields = payload.get('fields', {})
    cet1 = fields.get('total_cet1', {}).get('value')

    at1 = (
        fields.get('total_at1', {}).get('value', 0)
        if fields.get('total_at1')
        else 0
    )

    t2 = (
        fields.get('total_tier2', {}).get('value', 0)
        if fields.get('total_tier2')
        else 0
    )

    own = fields.get('total_own_funds', {}).get('value')

    if own is not None and cet1 is not None:
        if abs((cet1 + (at1 or 0) + (t2 or 0)) - own) > 1e-6:
            flags.append({
                'level': 'error',
                'code': 'VLD-OWN-SUM',
                'message': 'total_own_funds != sum(CET1, AT1, T2)'
            })

    # missing AT1/T2 assumption
    if fields.get('total_at1') is None:
        flags.append({
            'level': 'warning',
            'code': 'VLD-AT1-MISSING',
            'message': 'AT1 not provided — assumed zero'
        })

    return flags
