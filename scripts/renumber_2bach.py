"""Number each 2.º de Bachillerato topic 1..N in the order of its manifest.

Exercises keep their IDs and versions; only the displayed ``number`` changes.
Run it after merging branches that add exercises to the same topic, then rebuild
the index:

    python scripts/renumber_2bach.py          # report only
    python scripts/renumber_2bach.py --write
    python scripts/build_exercise_index.py
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

BANK = Path(__file__).resolve().parents[1] / "content" / "exercises" / "2bach"


def renumber_topic(topic_dir: Path, write: bool) -> tuple[int, int]:
    """Return (exercises in the topic, exercises whose number changes)."""
    manifest = json.loads((topic_dir / "_topic.json").read_text(encoding="utf-8"))
    number = changed = 0
    for filename in manifest["exercise_files"]:
        path = topic_dir / filename
        data = json.loads(path.read_text(encoding="utf-8"))
        exercises = sorted(data["exercises"], key=lambda exercise: exercise["number"])
        file_changed = 0
        for exercise in exercises:
            number += 1
            if exercise["number"] != number:
                exercise["number"] = number
                file_changed += 1
        if write and file_changed:
            path.write_text(
                json.dumps({**data, "exercises": exercises}, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        changed += file_changed
    return number, changed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help="save the new numbers")
    args = parser.parse_args()
    for topic_dir in sorted(BANK.glob("t*"), key=lambda path: int(path.name[1:])):
        total, changed = renumber_topic(topic_dir, args.write)
        print(f"{topic_dir.name}: {total} exercises, {changed} renumbered")


if __name__ == "__main__":
    main()
