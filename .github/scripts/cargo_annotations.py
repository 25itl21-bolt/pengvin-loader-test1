#!/usr/bin/env python3
"""Forward Cargo JSON compiler errors as GitHub Actions annotations."""

import json
import re
import sys

ANSI = re.compile(r"\x1b\[[0-9;]*m")
MAX_ANNOTATIONS = 50


def escape_data(value: str) -> str:
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def escape_property(value: str) -> str:
    return escape_data(value).replace(":", "%3A").replace(",", "%2C")


def main() -> None:
    errors = 0
    for line in sys.stdin:
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            print(line, end="", file=sys.stderr)
            continue

        if event.get("reason") != "compiler-message":
            continue
        message = event.get("message", {})
        if message.get("level") != "error":
            continue

        errors += 1
        if errors > MAX_ANNOTATIONS:
            continue

        rendered = ANSI.sub("", message.get("rendered") or message.get("message") or "Cargo error")
        rendered = rendered[:6000]
        properties = []
        spans = message.get("spans") or []
        if spans:
            span = spans[0]
            if span.get("file_name"):
                properties.append(f"file={escape_property(span['file_name'])}")
            if span.get("line_start") is not None:
                properties.append(f"line={span['line_start']}")
            if span.get("column_start") is not None:
                properties.append(f"col={span['column_start']}")
        prefix = "::error"
        if properties:
            prefix += " " + ",".join(properties)
        print(f"{prefix}::{escape_data(rendered)}")

    if errors > MAX_ANNOTATIONS:
        print(f"::notice title=Cargo errors::{errors} errors; showing the first {MAX_ANNOTATIONS}")


if __name__ == "__main__":
    main()
