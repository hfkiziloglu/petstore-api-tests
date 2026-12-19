"""API yanıtlarını api/schemas/ klasöründeki JSON şemalarına karşı doğrular."""

import json
from functools import lru_cache
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMA_DIR = Path(__file__).parent / "schemas"


@lru_cache
def _load_validator(schema_name):
    """Şema dosyasını bir kez okur; sonraki çağrılarda önbellekten döner."""
    with open(SCHEMA_DIR / f"{schema_name}.json", encoding="utf-8") as f:
        schema = json.load(f)
    Draft202012Validator.check_schema(schema)  # şemanın kendisi geçerli mi?
    # FORMAT_CHECKER olmadan "format": "date-time" gibi kurallar denetlenmez,
    # yalnızca belgeleme amaçlı kabul edilir.
    return Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)


def schema_errors(data, schema_name):
    """Veri şemaya uymuyorsa her hata için 'alan: neden' satırı döndürür."""
    validator = _load_validator(schema_name)
    errors = []
    for error in validator.iter_errors(data):
        path = "/".join(str(p) for p in error.absolute_path) or "<kök>"
        errors.append(f"{path}: {error.message}")
    return errors


def assert_matches_schema(data, schema_name):
    """Veri şemaya uymuyorsa testi okunabilir bir mesajla başarısız sayar."""
    errors = schema_errors(data, schema_name)
    assert not errors, f"'{schema_name}' şemasına uymayan alanlar:\n" + "\n".join(errors)
