#!/usr/bin/env python3
"""Preflight checks for CDS download scripts."""

from __future__ import annotations

import argparse
import importlib.metadata
import os
import shutil
import sys
import tempfile
from pathlib import Path


def status(label: str, ok: bool | None, detail: str) -> bool:
    marker = "PASS" if ok is True else "WARN" if ok is None else "FAIL"
    print(f"[{marker}] {label}: {detail}")
    return ok is not False


def package_version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def check_writable(path: Path, create: bool) -> bool:
    if not path.exists():
        if create:
            path.mkdir(parents=True, exist_ok=True)
        else:
            return status("output directory", None, f"{path} does not exist; create it before downloading")
    if not path.is_dir():
        return status("output directory", False, f"{path} is not a directory")
    try:
        with tempfile.NamedTemporaryFile(dir=path, prefix=".cds-doctor-", delete=True):
            pass
    except OSError as exc:
        return status("output directory", False, f"not writable: {exc}")
    return status("output directory", True, f"{path} is writable")


def check_disk(path: Path, min_free_gb: float) -> bool:
    target = path if path.exists() else path.parent
    usage = shutil.disk_usage(target)
    free_gb = usage.free / (1024**3)
    ok = free_gb >= min_free_gb
    return status("disk space", ok, f"{free_gb:.1f} GiB free; threshold {min_free_gb:.1f} GiB")


def check_cdsapi_config() -> bool:
    rc = Path.home() / ".cdsapirc"
    if rc.exists():
        return status("cdsapi credentials", True, f"found {rc}")
    return status("cdsapi credentials", None, "missing ~/.cdsapirc; create it from the CDS API setup page")


def check_datastores_config() -> bool:
    rc_path = os.environ.get("ECMWF_DATASTORES_RC_FILE")
    candidates = [Path(rc_path)] if rc_path else [Path.home() / ".ecmwfdatastoresrc"]
    env_ok = os.environ.get("ECMWF_DATASTORES_URL") and os.environ.get("ECMWF_DATASTORES_KEY")
    if env_ok:
        return status("datastores credentials", True, "found ECMWF_DATASTORES_URL and ECMWF_DATASTORES_KEY")
    for candidate in candidates:
        if candidate.exists():
            return status("datastores credentials", True, f"found {candidate}")
    return status(
        "datastores credentials",
        None,
        "missing ~/.ecmwfdatastoresrc or ECMWF_DATASTORES_URL/ECMWF_DATASTORES_KEY",
    )


def check_authentication(client: str) -> bool:
    if client == "datastores":
        try:
            from ecmwf.datastores import Client  # type: ignore

            Client().check_authentication()
        except Exception as exc:  # noqa: BLE001 - surface diagnostic from optional client
            return status("datastores authentication", False, str(exc))
        return status("datastores authentication", True, "authentication check succeeded")

    return status(
        "cdsapi authentication",
        None,
        "cdsapi has no cheap standalone auth check here; run a tiny accepted request if needed",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client", choices=("cdsapi", "datastores", "both"), default="both")
    parser.add_argument("--output-dir", type=Path, default=Path("."))
    parser.add_argument("--create-output-dir", action="store_true")
    parser.add_argument("--min-free-gb", type=float, default=1.0)
    parser.add_argument("--no-network", action="store_true", help="Skip authentication/network checks.")
    parser.add_argument("--check-auth", action="store_true", help="Run an authentication check when supported.")
    args = parser.parse_args()

    checks: list[bool] = []
    checks.append(status("python", sys.version_info >= (3, 9), sys.version.split()[0]))

    clients = ("cdsapi", "datastores") if args.client == "both" else (args.client,)
    if "cdsapi" in clients:
        version = package_version("cdsapi")
        checks.append(status("cdsapi package", version is not None, version or "not installed"))
        checks.append(check_cdsapi_config())
    if "datastores" in clients:
        version = package_version("ecmwf-datastores-client")
        checks.append(status("ecmwf-datastores-client package", version is not None, version or "not installed"))
        checks.append(check_datastores_config())

    checks.append(check_writable(args.output_dir, args.create_output_dir))
    checks.append(check_disk(args.output_dir, args.min_free_gb))

    if args.check_auth and args.no_network:
        checks.append(status("authentication", None, "--no-network set; auth check skipped"))
    elif args.check_auth:
        for client in clients:
            checks.append(check_authentication(client))

    if not all(checks):
        print("One or more required preflight checks failed.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
