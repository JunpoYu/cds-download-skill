#!/usr/bin/env python3
"""Build a deterministic CDS JSONL download manifest from a JSON request spec."""

from __future__ import annotations

import argparse
import itertools
import json
import re
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any


SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def as_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    return [value]


def clean(value: Any) -> str:
    if isinstance(value, list):
        value = "-".join(str(v) for v in value)
    text = str(value).replace(":", "")
    text = SAFE.sub("-", text).strip("-")
    return text or "all"


def default_chunk_by(request: dict[str, Any]) -> list[str]:
    fields = []
    for key in ("year", "month"):
        if key in request and len(as_list(request[key])) > 1:
            fields.append(key)
    return fields


def format_target(pattern: str, output_dir: Path, context: dict[str, Any]) -> str:
    clean_context = {key: clean(value) for key, value in context.items()}
    try:
        filename = pattern.format(**clean_context)
    except KeyError as exc:
        missing = exc.args[0]
        raise SystemExit(f"target_pattern references missing field: {missing}") from exc
    return str(output_dir / filename)


def build_rows(spec: dict[str, Any]) -> list[dict[str, Any]]:
    collection_id = spec["collection_id"]
    base_request = spec["request"]
    chunk_by = spec.get("chunk_by")
    if chunk_by is None:
        chunk_by = default_chunk_by(base_request)
    chunk_by = list(chunk_by)

    output_dir = Path(spec.get("output_dir", "."))
    extension = spec.get("extension", infer_extension(base_request))
    pattern = spec.get("target_pattern", "{collection_id}_{id}.{extension}")

    chunk_values = []
    for key in chunk_by:
        if key not in base_request:
            raise SystemExit(f"chunk_by field is missing from request: {key}")
        chunk_values.append([(key, value) for value in as_list(base_request[key])])

    combinations = itertools.product(*chunk_values) if chunk_values else [()]
    rows: list[dict[str, Any]] = []
    for combo in combinations:
        request = deepcopy(base_request)
        context: dict[str, Any] = {
            "collection_id": collection_id,
            "extension": extension,
        }
        id_parts = [clean(collection_id)]
        for key, value in combo:
            request[key] = [str(value)]
            context[key] = value
            id_parts.append(clean(value))

        for key, value in request.items():
            context.setdefault(key, value)

        row_id = clean("_".join(id_parts))
        context["id"] = row_id
        target = spec.get("target") or format_target(pattern, output_dir, context)
        rows.append(
            {
                "id": row_id,
                "collection_id": collection_id,
                "request": request,
                "target": target,
            }
        )

    rows.sort(key=lambda row: row["id"])
    return rows


def infer_extension(request: dict[str, Any]) -> str:
    data_format = str(request.get("data_format", request.get("format", "grib"))).lower()
    if "netcdf" in data_format or data_format in {"nc", "netcdf"}:
        return "nc"
    if "zip" in data_format:
        return "zip"
    return "grib"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path, help="JSON request spec.")
    parser.add_argument("--out", type=Path, default=Path("-"), help="Output JSONL path, or '-' for stdout.")
    parser.add_argument("--pretty", action="store_true", help="Print indented JSON objects for inspection.")
    args = parser.parse_args()

    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    rows = build_rows(spec)
    lines = [
        json.dumps(row, ensure_ascii=False, sort_keys=True, indent=2 if args.pretty else None)
        for row in rows
    ]
    output = "\n".join(lines) + "\n"
    if str(args.out) == "-":
        sys.stdout.write(output)
    else:
        args.out.write_text(output, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
