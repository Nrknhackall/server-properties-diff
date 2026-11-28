"""Compare two Minecraft server.properties files without modifying either."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence


class PropertiesParseError(ValueError):
    """Raised when a non-comment property line cannot be parsed safely."""


def parse_properties(text: str, source: str = "<input>") -> dict[str, str]:
    """Parse the key/value syntax commonly used by Minecraft server.properties.

    Comments beginning with # or ! and blank lines are ignored. The first =, :,
    or whitespace separates key and value. Duplicate keys and malformed lines
    raise an error instead of silently losing data.
    """
    properties: dict[str, str] = {}
    first_lines: dict[str, int] = {}

    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.lstrip(" \t\f")
        if not line or line.startswith(("#", "!")):
            continue

        separator = next(
            (index for index, char in enumerate(line) if char in "=: \t\f"),
            None,
        )
        if separator is None:
            raise PropertiesParseError(
                f"{source}:{line_number}: expected a key/value separator (=, :, or whitespace)"
            )

        key = line[:separator].rstrip(" \t\f")
        remainder = line[separator:]
        remainder = remainder.lstrip(" \t\f")
        if remainder.startswith(("=", ":")):
            remainder = remainder[1:].lstrip(" \t\f")
        if not key:
            raise PropertiesParseError(f"{source}:{line_number}: property key is empty")
        if key in properties:
            raise PropertiesParseError(
                f"{source}:{line_number}: duplicate key {key!r}; first defined on line {first_lines[key]}"
            )

        properties[key] = remainder
        first_lines[key] = line_number

    return properties


def compare_properties(before: dict[str, str], after: dict[str, str]) -> dict[str, dict[str, object]]:
    """Return stable added, removed, and changed property groups."""
    before_keys = set(before)
    after_keys = set(after)
    added = {key: after[key] for key in sorted(after_keys - before_keys)}
    removed = {key: before[key] for key in sorted(before_keys - after_keys)}
    changed = {
        key: {"before": before[key], "after": after[key]}
        for key in sorted(before_keys & after_keys)
        if before[key] != after[key]
    }
    return {"added": added, "removed": removed, "changed": changed}


def _text_report(diff: dict[str, dict[str, object]]) -> str:
    groups: tuple[tuple[str, str], ...] = (
        ("added", "Added"),
        ("removed", "Removed"),
        ("changed", "Changed"),
    )
    if not any(diff[group] for group, _ in groups):
        return "No differences."

    lines: list[str] = []
    for group, title in groups:
        entries = diff[group]
        if not entries:
            continue
        lines.append(f"{title} ({len(entries)}):")
        for key, value in entries.items():
            if group == "changed":
                values = value
                assert isinstance(values, dict)
                lines.append(f"  {key}: {values['before']!r} -> {values['after']!r}")
            else:
                lines.append(f"  {key} = {value!r}")
    return "\n".join(lines)


def _read_properties(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8-sig")
    return parse_properties(text, str(path))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="server-properties-diff",
        description="Compare Minecraft server.properties files without changing them.",
    )
    parser.add_argument("before", type=Path, help="older or reference properties file")
    parser.add_argument("after", type=Path, help="newer properties file")
    parser.add_argument(
        "--format", choices=("text", "json"), default="text", help="output format (default: text)"
    )
    args = parser.parse_args(argv)

    try:
        before = _read_properties(args.before)
        after = _read_properties(args.after)
    except (OSError, UnicodeError, PropertiesParseError) as error:
        print(f"server-properties-diff: {error}", file=sys.stderr)
        return 2

    diff = compare_properties(before, after)
    if args.format == "json":
        print(json.dumps(diff, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(_text_report(diff))
    return 1 if any(diff[group] for group in ("added", "removed", "changed")) else 0


if __name__ == "__main__":
    raise SystemExit(main())
