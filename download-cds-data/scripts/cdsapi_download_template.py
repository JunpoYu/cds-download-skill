#!/usr/bin/env python3
"""Robust manifest-driven downloader for cdsapi."""

from __future__ import annotations

import argparse
import json
import logging
import time
import warnings
from pathlib import Path
from typing import Any


def load_manifest(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        for key in ("id", "collection_id", "request", "target"):
            if key not in row:
                raise SystemExit(f"{path}:{line_number} missing required key: {key}")
        rows.append(row)
    return rows


def configure_logging(log_path: Path | None) -> None:
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if log_path:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_path, encoding="utf-8"))
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=handlers,
    )


def configure_warnings(show_warnings: bool) -> None:
    if show_warnings:
        warnings.simplefilter("default")
    else:
        warnings.filterwarnings("ignore", category=UserWarning)


def log_event(event: str, row: dict[str, Any], **extra: Any) -> None:
    payload = {
        "event": event,
        "id": row.get("id"),
        "collection_id": row.get("collection_id"),
        "target": row.get("target"),
        **extra,
    }
    logging.info(json.dumps(payload, ensure_ascii=False, sort_keys=True))


def is_complete(path: Path) -> bool:
    return path.exists() and path.stat().st_size > 0


def download_row(client: Any, row: dict[str, Any], retries: int, sleep_seconds: float) -> bool:
    target = Path(row["target"])
    tmp_target = target.with_name(target.name + ".part")
    target.parent.mkdir(parents=True, exist_ok=True)

    if is_complete(target):
        log_event("skip_existing", row, size=target.stat().st_size)
        return True

    if tmp_target.exists():
        tmp_target.unlink()

    for attempt in range(1, retries + 2):
        try:
            log_event("start", row, attempt=attempt, request=row["request"])
            client.retrieve(row["collection_id"], row["request"], str(tmp_target))
            if not is_complete(tmp_target):
                raise RuntimeError(f"download produced empty or missing temporary file: {tmp_target}")
            tmp_target.replace(target)
            log_event("success", row, size=target.stat().st_size)
            return True
        except Exception as exc:  # noqa: BLE001 - downloader must summarize arbitrary client errors
            log_event("failure", row, attempt=attempt, error=repr(exc))
            if tmp_target.exists():
                tmp_target.unlink()
            if attempt > retries:
                break
            time.sleep(sleep_seconds * attempt)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="JSONL manifest from build_manifest.py.")
    parser.add_argument("--log", type=Path, help="Optional log file.")
    parser.add_argument("--timeout", type=float, default=600.0)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--sleep", type=float, default=30.0, help="Base sleep seconds between retries.")
    parser.add_argument("--quiet", action="store_true", help="Pass quiet=True to cdsapi.Client.")
    parser.add_argument("--debug", action="store_true", help="Pass debug=True to cdsapi.Client.")
    parser.add_argument("--show-warnings", action="store_true", help="Show non-critical Python warnings.")
    args = parser.parse_args()

    configure_logging(args.log)
    configure_warnings(args.show_warnings)
    rows = load_manifest(args.manifest)
    if not rows:
        raise SystemExit("Manifest has no rows.")

    print("Reminder: accept the Terms of Use for each CDS dataset manually before downloading.")
    print("Credentials must be in ~/.cdsapirc; this script never embeds API keys.")

    try:
        import cdsapi  # type: ignore
    except ImportError as exc:
        raise SystemExit('Missing dependency. Install with: python3 -m pip install "cdsapi>=0.7.7"') from exc

    client = cdsapi.Client(timeout=args.timeout, quiet=args.quiet, debug=args.debug)
    failures: list[dict[str, Any]] = []
    for row in rows:
        if not download_row(client, row, retries=args.retries, sleep_seconds=args.sleep):
            failures.append(row)

    if failures:
        logging.error("Failed rows: %s", ", ".join(row["id"] for row in failures))
        print("Some downloads failed. Inspect the log, then rerun the same command; completed files are skipped.")
        print("For CDS error triage, run scripts/diagnose_cds_error.py on the error text.")
        return 1

    print(f"All {len(rows)} manifest rows are complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
