"""Fill in origin.exam of every PAU exercise from its origin.reference.

Read-only by default; add --write to save. Safe to run again: exercises that
already have the right fields do not change. References that cannot be parsed
are listed and left alone.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.pau_exam import PAU_KINDS, parse_exam_reference


def with_exam(origin: dict, exam: dict) -> dict:
    """Copy of origin with exam placed right after reference."""
    updated = {}
    for key, value in origin.items():
        if key == "exam":
            continue
        updated[key] = value
        if key == "reference":
            updated["exam"] = exam
    return updated


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="save the changes")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    total = changed = 0
    unparsed: list[str] = []
    for path in sorted((root / "content" / "exercises").glob("*/t*/pau_*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        file_changed = False
        for exercise in data["exercises"]:
            origin = exercise["origin"]
            if origin["kind"] not in PAU_KINDS:
                continue
            total += 1
            exam = parse_exam_reference(origin["reference"])
            if exam is None:
                unparsed.append(f"{exercise['id']}: {origin['reference']}")
            elif origin.get("exam") != exam:
                exercise["origin"] = with_exam(origin, exam)
                changed += 1
                file_changed = True
        if file_changed and args.write:
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"PAU exercises: {total}. {'Updated' if args.write else 'To update'}: {changed}. Not parsed: {len(unparsed)}.")
    for line in unparsed:
        print(f"- {line}")
    return 1 if unparsed else 0


if __name__ == "__main__":
    raise SystemExit(main())
