#!/usr/bin/env python3
"""Recoverable manifest-driven downloader for ecmwf-datastores-client."""

from __future__ import annotations

import argparse
import hashlib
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


def load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def save_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(path.name + ".part")
    tmp_path.write_text(json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp_path.replace(path)


def configure_logging(log_path: Path | None) -> None:
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if log_path:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_path, encoding="utf-8"))
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=handlers)


def configure_warnings(show_warnings: bool) -> None:
    if show_warnings:
        warnings.simplefilter("default")
    else:
        warnings.filterwarnings("ignore", category=UserWarning)


def request_hash(row: dict[str, Any]) -> str:
    payload = {
        "collection_id": row["collection_id"],
        "request": row["request"],
        "target": row["target"],
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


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


def submit_if_needed(client: Any, row: dict[str, Any], state: dict[str, Any], state_path: Path, download_only: bool) -> str | None:
    entry = state.setdefault(row["id"], {"target": row["target"], "collection_id": row["collection_id"]})
    current_hash = request_hash(row)
    saved_hash = entry.get("request_hash")
    if saved_hash and saved_hash != current_hash:
        raise RuntimeError(
            f"Saved request id for row {row['id']} belongs to a different request/target. "
            "Use a new row id or remove the stale state entry before resubmitting."
        )
    request_id = entry.get("request_id")
    if request_id:
        entry["request_hash"] = current_hash
        save_state(state_path, state)
        return str(request_id)
    if download_only:
        log_event("missing_request_id", row)
        return None

    remote = client.submit(row["collection_id"], row["request"])
    request_id = remote.request_id
    entry.update(
        {
            "request_id": request_id,
            "request_hash": current_hash,
            "status": getattr(remote, "status", "submitted"),
            "target": row["target"],
            "collection_id": row["collection_id"],
        }
    )
    save_state(state_path, state)
    log_event("submitted", row, request_id=request_id, status=entry["status"])
    return str(request_id)


def download_result(client: Any, row: dict[str, Any], request_id: str, state: dict[str, Any], state_path: Path) -> bool:
    target = Path(row["target"])
    tmp_target = target.with_name(target.name + ".part")
    target.parent.mkdir(parents=True, exist_ok=True)

    if is_complete(target):
        state.setdefault(row["id"], {})["status"] = "downloaded"
        save_state(state_path, state)
        log_event("skip_existing", row, request_id=request_id, size=target.stat().st_size)
        return True

    if tmp_target.exists():
        tmp_target.unlink()

    remote = client.get_remote(request_id)
    state.setdefault(row["id"], {}).update(
        {
            "request_id": request_id,
            "status": getattr(remote, "status", "unknown"),
            "results_ready": bool(getattr(remote, "results_ready", False)),
        }
    )
    save_state(state_path, state)

    log_event(
        "download_start",
        row,
        request_id=request_id,
        status=state[row["id"]]["status"],
        results_ready=state[row["id"]]["results_ready"],
    )
    remote.download(str(tmp_target))
    if not is_complete(tmp_target):
        raise RuntimeError(f"download produced empty or missing temporary file: {tmp_target}")
    tmp_target.replace(target)
    state[row["id"]].update({"status": "downloaded", "target": str(target), "size": target.stat().st_size})
    save_state(state_path, state)
    log_event("success", row, request_id=request_id, size=target.stat().st_size)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="JSONL manifest from build_manifest.py.")
    parser.add_argument("--state", type=Path, default=Path("datastores_state.json"))
    parser.add_argument("--log", type=Path)
    parser.add_argument("--timeout", type=float, default=600.0)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--sleep", type=float, default=30.0)
    parser.add_argument("--download-only", action="store_true", help="Do not submit rows without saved request ids.")
    parser.add_argument("--submit-only", action="store_true", help="Submit missing jobs and save request ids, but do not download.")
    parser.add_argument("--check-auth", action="store_true")
    parser.add_argument("--show-warnings", action="store_true", help="Show non-critical Python warnings.")
    args = parser.parse_args()

    configure_logging(args.log)
    configure_warnings(args.show_warnings)
    rows = load_manifest(args.manifest)
    if not rows:
        raise SystemExit("Manifest has no rows.")

    print("Reminder: accept the Terms of Use for each CDS dataset manually before downloading.")
    print("Credentials must be in ~/.ecmwfdatastoresrc or ECMWF_DATASTORES_* variables.")

    try:
        from ecmwf.datastores import Client  # type: ignore
    except ImportError as exc:
        raise SystemExit("Missing dependency. Install with: python3 -m pip install ecmwf-datastores-client") from exc

    client = Client(timeout=args.timeout)
    if args.check_auth:
        client.check_authentication()

    state = load_state(args.state)
    failures: list[str] = []
    for row in rows:
        request_id = submit_if_needed(client, row, state, args.state, args.download_only)
        if not request_id:
            failures.append(row["id"])
            continue
        if args.submit_only:
            continue

        for attempt in range(1, args.retries + 2):
            try:
                download_result(client, row, request_id, state, args.state)
                break
            except Exception as exc:  # noqa: BLE001 - keep state and summarize client errors
                log_event("failure", row, request_id=request_id, attempt=attempt, error=repr(exc))
                state.setdefault(row["id"], {}).update({"status": "failed", "last_error": repr(exc)})
                save_state(args.state, state)
                if attempt > args.retries:
                    failures.append(row["id"])
                    break
                time.sleep(args.sleep * attempt)

    if failures:
        logging.error("Failed rows: %s", ", ".join(failures))
        print("Some rows failed or lack request ids. Rerun with the same --state file to resume.")
        return 1

    if args.submit_only:
        print(f"Submitted/resolved request ids for {len(rows)} rows. State: {args.state}")
    else:
        print(f"All {len(rows)} manifest rows are complete or downloaded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
