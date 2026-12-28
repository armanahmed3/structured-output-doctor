#!/usr/bin/env python3
"""Structured Output Doctor — validate and safely repair LLM JSON output.

LLMs asked for JSON return code fences, trailing commas, numbers as strings
and enums in the wrong case. This tool validates the output against a small
schema (required fields, types, enums, ranges, string lengths), applies only
*safe* repairs, lists every repair it made, and never invents a missing
value — a missing required field stays missing and the verdict is INVALID.

Verdicts: VALID / REPAIRED / INVALID. CI exit codes 0 / 1 / 2.
Python standard library only. No API keys, no network.
"""

from __future__ import annotations

import argparse
import json
import re
import sys

TYPES = ("string", "integer", "number", "boolean", "array", "object")


def _type_ok(value, type_name: str) -> bool:
    if type_name == "string":
        return isinstance(value, str)
    if type_name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if type_name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if type_name == "boolean":
        return isinstance(value, bool)
    if type_name == "array":
        return isinstance(value, list)
    if type_name == "object":
        return isinstance(value, dict)
    return False


def parse_output(raw) -> tuple[object, list[str], str | None]:
    """Parse raw LLM output, applying text-level safe repairs.

    Returns (value, repairs, error). Repairs are listed, never silent.
    """
    repairs: list[str] = []
    if isinstance(raw, (dict, list)):
        return raw, repairs, None
    if not isinstance(raw, str):
        return None, repairs, f"output is {type(raw).__name__}, expected JSON text or object"
    text = raw.strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL)
    if fence:
        text = fence.group(1).strip()
        repairs.append("stripped markdown code fence")
    try:
        return json.loads(text), repairs, None
    except json.JSONDecodeError:
        pass
    fixed = re.sub(r",\s*([}\]])", r"\1", text)
    if fixed != text:
        try:
            value = json.loads(fixed)
            repairs.append("removed trailing comma(s)")
            return value, repairs, None
        except json.JSONDecodeError:
            pass
    start, end = text.find("{"), text.rfind("}")
    if start > 0 and end > start:
        try:
            value = json.loads(re.sub(r",\s*([}\]])", r"\1", text[start:end + 1]))
            repairs.append("extracted JSON object from surrounding prose")
            return value, repairs, None
        except json.JSONDecodeError:
            pass
    return None, repairs, "output is not parseable JSON"


def _repair_value(field: str, value, spec: dict, repairs: list[str]):
    """Field-level safe repairs: numeric/boolean strings, enum case, trim."""
    type_name = spec.get("type")
    if isinstance(value, str) and type_name in ("integer", "number"):
        try:
            number = float(value.strip())
            repaired = int(number) if type_name == "integer" and number.is_integer() else number
            if type_name == "integer" and not float(repaired).is_integer():
                return value
            repairs.append(f"{field}: converted numeric string {value!r} to {repaired!r}")
            return repaired
        except ValueError:
            return value
    if isinstance(value, str) and type_name == "boolean" \
            and value.strip().lower() in ("true", "false"):
        repaired = value.strip().lower() == "true"
        repairs.append(f"{field}: converted string {value!r} to boolean {repaired}")
        return repaired
    if isinstance(value, str) and spec.get("enum"):
        for option in spec["enum"]:
            if isinstance(option, str) and option.lower() == value.strip().lower() \
                    and option != value:
                repairs.append(f"{field}: normalised enum case {value!r} to {option!r}")
                return option
    if isinstance(value, str) and value != value.strip():
        repairs.append(f"{field}: trimmed surrounding whitespace")
        return value.strip()
    return value


def validate(schema: dict, raw) -> dict:
    """Validate raw LLM output against schema. Never invents missing values."""
    value, repairs, error = parse_output(raw)
    violations: list[str] = []
    warnings: list[str] = []
    if error:
        return {"verdict": "INVALID", "value": None, "repairs": repairs,
                "violations": [error], "warnings": warnings}
    if not isinstance(value, dict):
        return {"verdict": "INVALID", "value": value, "repairs": repairs,
                "violations": ["top-level output is not a JSON object"],
                "warnings": warnings}

    value = dict(value)
    for field, spec in schema.items():
        if field not in value or value[field] is None:
            if spec.get("required"):
                violations.append(
                    f"{field}: required field is missing — not invented, "
                    f"the model must supply it")
            continue
        value[field] = _repair_value(field, value[field], spec, repairs)
        v = value[field]
        type_name = spec.get("type")
        if type_name and type_name in TYPES and not _type_ok(v, type_name):
            violations.append(f"{field}: expected {type_name}, got "
                              f"{type(v).__name__} ({v!r})")
            continue
        if spec.get("enum") is not None and v not in spec["enum"]:
            violations.append(f"{field}: {v!r} is not one of {spec['enum']}")
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            if spec.get("min") is not None and v < spec["min"]:
                violations.append(f"{field}: {v} is below minimum {spec['min']}")
            if spec.get("max") is not None and v > spec["max"]:
                violations.append(f"{field}: {v} is above maximum {spec['max']}")
        if isinstance(v, str):
            if spec.get("min_length") is not None and len(v) < spec["min_length"]:
                violations.append(f"{field}: shorter than {spec['min_length']} characters")
            if spec.get("max_length") is not None and len(v) > spec["max_length"]:
                violations.append(f"{field}: longer than {spec['max_length']} characters")
    for field in value:
        if field not in schema:
            warnings.append(f"{field}: not in schema (kept, but flagged)")

    verdict = "INVALID" if violations else ("REPAIRED" if repairs else "VALID")
    return {"verdict": verdict, "value": value, "repairs": repairs,
            "violations": violations, "warnings": warnings}


def format_report(result: dict) -> str:
    lines = [f"## Structured output: {result['verdict']}"]
    if result["repairs"]:
        lines += ["", "### Safe repairs applied"] + [f"- {r}" for r in result["repairs"]]
    if result["violations"]:
        lines += ["", "### Violations (not repaired — would mean inventing data)"] \
            + [f"- {v}" for v in result["violations"]]
    if result["warnings"]:
        lines += ["", "### Warnings"] + [f"- {w}" for w in result["warnings"]]
    if result["value"] is not None:
        lines += ["", "### Resulting value", "```json",
                  json.dumps(result["value"], indent=2), "```"]
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", help='JSON file: {"schema": {...}, "output": <raw LLM output>}')
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    with open(args.file, encoding="utf-8") as fh:
        payload = json.load(fh)
    result = validate(payload.get("schema", {}), payload.get("output"))
    print(json.dumps(result, indent=2) if args.json else format_report(result))
    return {"VALID": 0, "REPAIRED": 1, "INVALID": 2}[result["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
