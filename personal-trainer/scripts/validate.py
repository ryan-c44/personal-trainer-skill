#!/usr/bin/env python3
"""Validate coach-data JSON files against the schemas in ../schemas.

Usage:
    python3 personal-trainer/scripts/validate.py [DIR ...]

Each DIR (default: ./coach-data) is checked for athlete-profile.json,
lift-log.json and nutrition.json; files that are missing are skipped.
Needs the `jsonschema` package (pip install jsonschema).
Exit status is 1 if any file is invalid.
"""
import json
import sys
from pathlib import Path

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError:
    sys.exit("validate.py needs jsonschema: pip install jsonschema")

SCHEMAS = Path(__file__).resolve().parent.parent / "schemas"
FILES = ["athlete-profile.json", "lift-log.json", "nutrition.json"]


def extra_checks(name, data):
    """Rules JSON Schema cannot express."""
    errors = []
    if name == "lift-log.json":
        seen = set()
        for w in data.get("working_weights", []):
            key = w["exercise"].casefold()
            if key in seen:
                errors.append(f"working_weights: '{w['exercise']}' is listed twice")
            seen.add(key)
        dates = [s["date"] for s in data.get("sessions", [])]
        if dates != sorted(dates):
            errors.append("sessions: not in date order")
        for i, s in enumerate(data.get("sessions", [])):
            for j, e in enumerate(s["exercises"]):
                if isinstance(e["reps"], list) and len(e["reps"]) != e["sets"]:
                    errors.append(
                        f"sessions[{i}].exercises[{j}]: {len(e['reps'])} rep counts for {e['sets']} sets"
                    )
    if name == "nutrition.json":
        for key in ("check_ins", "meal_plans", "previous_targets"):
            field = {"check_ins": "date", "meal_plans": "week_of", "previous_targets": "set_on"}[key]
            dates = [x[field] for x in data.get(key, [])]
            if dates != sorted(dates):
                errors.append(f"{key}: not in date order")
    return errors


def validate_dir(directory):
    ok = True
    for name in FILES:
        path = directory / name
        if not path.exists():
            continue
        schema = json.loads((SCHEMAS / name.replace(".json", ".schema.json")).read_text())
        try:
            data = json.loads(path.read_text())
        except json.JSONDecodeError as exc:
            print(f"FAIL {path}: not valid JSON ({exc})")
            ok = False
            continue
        validator = Draft202012Validator(schema, format_checker=FormatChecker())
        errors = [
            f"{'/'.join(map(str, e.absolute_path)) or '(root)'}: {e.message}"
            for e in sorted(validator.iter_errors(data), key=lambda e: list(map(str, e.absolute_path)))
        ]
        if not errors:
            errors = extra_checks(name, data)
        if errors:
            ok = False
            print(f"FAIL {path}")
            for err in errors:
                print(f"  - {err}")
        else:
            print(f"ok   {path}")
    return ok


def main(argv):
    dirs = [Path(a) for a in argv] or [Path("coach-data")]
    results = [validate_dir(d) for d in dirs]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
