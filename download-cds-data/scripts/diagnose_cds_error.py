#!/usr/bin/env python3
"""Diagnose common CDS API error messages."""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    name: str
    patterns: tuple[str, ...]
    cause: str
    action: str
    code_change: str


RULES: tuple[Rule, ...] = (
    Rule(
        "Timeout or transient connection delay",
        ("timeout", "connecttimeouterror", "read timed out", "max retries exceeded"),
        "The client could not communicate with CDS reliably before the timeout.",
        "Retry with a longer timeout such as 600 seconds; also check local network stability.",
        "Set a larger client timeout and keep idempotent retry logic.",
    ),
    Rule(
        "Proxy or firewall problem",
        ("proxyerror", "cannot connect to proxy", "proxy server"),
        "A local proxy, firewall, or HTTPS/443 rule is blocking the request.",
        "Verify proxy environment variables and that HTTPS port 443 can reach CDS.",
        "Do not change request keys; fix network/proxy configuration first.",
    ),
    Rule(
        "Authentication failure",
        ("401", "authorization required", "not authorised", "unauthorized"),
        "The CDS credential is missing, wrong, expired, or belongs to the wrong service.",
        "Check ~/.cdsapirc or ~/.ecmwfdatastoresrc and regenerate the token if needed.",
        "Never paste the token into the script; keep credential files or environment variables.",
    ),
    Rule(
        "Terms of Use not accepted",
        ("has not agreed", "terms and conditions", "licence", "license agreement"),
        "The account has not accepted this dataset's required Terms of Use.",
        "Open the dataset page while logged in and accept the Terms of Use manually.",
        "No code change is required unless the script should print a clearer preflight reminder.",
    ),
    Rule(
        "Request too large",
        ("maximum retrieve size", "please split your request", "request too large"),
        "The request exceeds the dataset's retrieve size limit.",
        "Split the request by month, variable, level, time, or day until each chunk is smaller.",
        "Change chunking/manifest design; retries alone will not fix this.",
    ),
    Rule(
        "Too many requested items",
        ("requesting", "items", "limit is"),
        "The request contains more field/time/level items than the service allows.",
        "Reduce chunk size, usually by variable, level, time group, or day.",
        "Change chunking/manifest design; do not only increase timeout.",
    ),
    Rule(
        "Invalid request keys or values",
        ("ambiguous parameter", "missing mandatory", "not valid", "no request"),
        "A request key or value does not match the dataset form/API request schema.",
        "Rebuild the request from the dataset page's Show API request code or constraints.",
        "Update the request dictionary; do not guess renamed keys.",
    ),
    Rule(
        "No data for requested subset",
        ("no data is available", "request returned no data"),
        "The selected dates, variables, levels, area, or product type are unavailable.",
        "Check the subset in the CDS web form or apply constraints before submitting.",
        "Narrow or correct request values; logging the request payload helps confirm this.",
    ),
    Rule(
        "CDS-side NetCDF conversion failure",
        ("violates format constraints", "different resolution", "netcdf", "conversion"),
        "The server-side GRIB-to-NetCDF conversion failed or the request is too large/mixed.",
        "Request GRIB in smaller chunks, then convert locally if NetCDF is needed.",
        "Prefer GRIB for large ERA5 workflows and split mixed variables.",
    ),
    Rule(
        "Service-side cancellation or disappeared request",
        ("cancelled by cds admin", "disappeared from running requests list"),
        "The CDS service interrupted or lost the running request.",
        "Resubmit safely, or resume by request id if using ecmwf-datastores-client.",
        "Use idempotent target files and saved request ids for large workflows.",
    ),
    Rule(
        "Backend archive issue",
        ("mars tunnel", "marsexception", "mars server"),
        "The backend archive or MARS connection failed.",
        "Check CDS status/forum and retry later; split large requests if size is also mentioned.",
        "Keep retry/resume support; request-key changes may not help.",
    ),
)


def read_input(args: argparse.Namespace) -> str:
    chunks: list[str] = []
    if args.text:
        chunks.append(args.text)
    if args.file:
        chunks.append(args.file.read_text(encoding="utf-8", errors="replace"))
    if not chunks and not sys.stdin.isatty():
        chunks.append(sys.stdin.read())
    if not chunks:
        raise SystemExit("Provide --text, --file, or pipe an error log on stdin.")
    return "\n".join(chunks)


def match_rules(text: str) -> list[Rule]:
    haystack = text.lower()
    matches: list[Rule] = []
    for rule in RULES:
        if all(token in haystack for token in rule.patterns[:1]) or any(
            re.search(re.escape(token), haystack) for token in rule.patterns
        ):
            matches.append(rule)
    specific_names = {rule.name for rule in matches} - {"Invalid request keys or values"}
    if "Invalid request keys or values" in {rule.name for rule in matches} and specific_names:
        matches = [
            rule
            for rule in matches
            if rule.name != "Invalid request keys or values"
            or not any(
                name
                in {
                    "Request too large",
                    "Too many requested items",
                    "No data for requested subset",
                    "CDS-side NetCDF conversion failure",
                }
                for name in specific_names
            )
        ]
    return matches


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", help="Error text to diagnose.")
    parser.add_argument("--file", type=__import__("pathlib").Path, help="File containing error text.")
    args = parser.parse_args()

    text = read_input(args)
    matches = match_rules(text)
    if not matches:
        print("Diagnosis: no bundled rule matched confidently.")
        print("Next action: compare the request with the CDS dataset page's Show API request code.")
        print("Also check credentials, Terms of Use, CDS status, and request size.")
        return 2

    for index, rule in enumerate(matches, start=1):
        print(f"Diagnosis {index}: {rule.name}")
        print(f"Likely cause: {rule.cause}")
        print(f"Next action: {rule.action}")
        print(f"Code change: {rule.code_change}")
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
