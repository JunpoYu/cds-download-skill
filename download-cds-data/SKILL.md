---
name: download-cds-data
description: >-
  Design, generate, audit, and troubleshoot robust Python workflows for downloading data from the
  Copernicus Climate Data Store (CDS), especially ERA5 and ERA5-Land. Use when the user asks about
  CDS, Copernicus Climate Data Store, ERA5, ERA5-Land, cdsapi, ecmwf-datastores-client,
  ecmwf.datastores, API request code, request splitting, batch downloads, resumable downloads,
  CDS credentials, .cdsapirc, .ecmwfdatastoresrc, CDS Terms of Use, GRIB/netCDF choices, or CDS
  error logs such as timeout, request too large, no data, not authorised, missing licence, invalid
  keywords, failed jobs, or disappeared requests.
---

# CDS Data Download

Use this skill to turn a CDS data need into a request design, a reliable downloader, or a concrete
diagnosis of an existing script/error log.

Default stance: ERA5 and ERA5-Land get first-class handling. For other CDS datasets, use the same
workflow but treat the dataset page's "Show API request code" as the source of truth for request
keys and values.

## Required Workflow

1. Identify the task mode: `request design`, `new downloader`, or `diagnose/fix`.
2. Collect the minimum missing fields using the Missing Information Policy below.
3. Choose the client:
   - Explain `cdsapi` vs `ecmwf-datastores-client` when the choice affects the result.
   - Default to `cdsapi` unless the user chooses otherwise.
   - Prefer `ecmwf-datastores-client` for metadata, constraints, async jobs, saved request ids,
     job inspection, or recovery of submitted jobs.
4. Design chunks before writing the downloader. For ERA5/ERA5-Land, default to monthly chunks;
   split further by variable, level, or time if the request is large or the user has seen size/item
   limit errors.
5. Generate scripts that are idempotent: deterministic target names, skip non-empty completed
   files, write to temporary files first, log every request, and summarize failures.
6. If using `ecmwf-datastores-client`, preserve and reuse request ids using the Request Reuse
   Policy below.
7. Add a preflight step: package/version checks, credential file or environment checks, output
   directory writability, disk-space warning, and optional authentication check.
8. If starting a live download, monitor the first download attempt using the Live Download
   Monitoring Policy below.
9. Add failure guidance in the output. Never leave the user with only a Python traceback.

## Missing Information Policy

If the user request is underspecified, do not generate a final executable downloader yet. Ask
focused follow-up questions until the required fields are known:

- dataset or collection id
- variable names exactly as CDS expects them
- date range and temporal resolution
- time of day selection
- level selection when applicable
- spatial area or explicit global scope
- output format and target directory
- whether the dataset Terms of Use have been accepted

When useful, propose conservative defaults, but label them as assumptions and ask the user to
confirm. For ERA5/ERA5-Land, default suggestions may include monthly chunks, GRIB for large jobs,
and global area only if the user explicitly confirms global data. Do not silently assume these
values.

If the user wants to proceed despite missing fields, generate a parameterized template with clear
placeholders instead of a ready-to-run script.

## Request Reuse Policy

For workflows that use `ecmwf-datastores-client`, do not blindly resubmit a request after network
errors, interrupted downloads, or agent restarts. Persist a state file that maps each manifest row
or deterministic chunk id to:

- collection id
- request payload hash or exact request payload
- target path
- request id
- last known status
- last error, if any

Before calling `submit()`, check whether a saved request id exists for the same chunk. If it exists,
reuse `get_remote(request_id)`, `get_results(request_id)`, or `download_results(request_id, target)`
instead of submitting again. Only submit a new request when there is no saved request id, the saved
request id is known to be invalid/expired, or the user explicitly asks to resubmit.

For `cdsapi`, do not promise request-id recovery unless the script actually captures a service
request id. Use completed-file skipping, `.part` files, deterministic manifest rows, and retry
logging as the fallback. If avoiding duplicate queued CDS requests is important, recommend the
`ecmwf-datastores-client` async workflow.

## Chinese-User Mode

When the user writes in Chinese, respond naturally in Chinese for explanations and questions.
Keep Python identifiers, CLI flags, filenames, and code comments in clear English. Ask for missing
download parameters in Chinese, but do not translate official request keys such as `variable`,
`product_type`, `pressure_level`, or `data_format`.

## Safety Rules

- Never hard-code API keys. Use `~/.cdsapirc`, `~/.ecmwfdatastoresrc`, or documented environment
  variables.
- Remind the user that each dataset's Terms of Use must be accepted manually from the CDS dataset
  page before API download.
- Do not invent CDS request keys. If exact keys are uncertain, tell the user to paste the dataset
  page "Show API request code" snippet, or use `ecmwf-datastores-client` constraints/catalogue
  helpers where appropriate.
- Prefer GRIB for large ERA5 requests when CDS-side netCDF conversion is likely to fail; mention
  local conversion to NetCDF as a safer follow-up.
- Keep live-download tests opt-in. Normal validation must not consume API quota or require
  credentials.

## Live Download Monitoring Policy

When the agent starts a real CDS download command for the user, do not launch it and immediately
stop. Monitor the process until one of these happens:

- the first visible download progress output/progress bar appears
- the first target file begins growing in size and the transfer rate can be estimated
- the process fails
- 5 minutes pass without a visible progress signal

If no download progress appears within 5 minutes, tell the user that the request may still be
queued server-side or waiting for CDS processing, and summarize the current log/status. Do not keep
polling indefinitely.

If a transfer rate can be estimated and it stays below 100 KB/s for the first observed download
window, warn the user that the connection is slow. Suggest continuing if the file is small, reducing
chunk size, checking the network/proxy, or retrying later. Do not abort automatically unless the
user asked for a speed cutoff.

## Log Noise Policy

Default generated scripts should keep logs useful during long downloads:

- show progress, target path, chunk id, request id when available, retries, failures, and final
  summary
- suppress or de-duplicate warnings that do not affect the download result
- keep actionable warnings visible: authentication, Terms of Use, request size, invalid request
  keys, no data, disk space, file overwrite, failed retries, and slow speed
- make debug/noisy output opt-in with flags such as `--verbose`, `--debug`, or `--show-warnings`

Do not suppress errors or warnings that explain why a request cannot be downloaded. Do not hide the
first progress signal, because live-download monitoring depends on it.

## Bundled Resources

Open only the reference needed for the current task:

| File | Open when |
|---|---|
| `references/api-selection.md` | Choosing between `cdsapi` and `ecmwf-datastores-client` |
| `references/cdsapi-patterns.md` | Writing or checking a `cdsapi` script |
| `references/datastores-patterns.md` | Writing async/recoverable `ecmwf.datastores` workflows |
| `references/request-design.md` | Designing ERA5 chunks, manifests, file names, and formats |
| `references/error-handling.md` | Diagnosing CDS exceptions or failed downloads |
| `references/examples.md` | Needing copyable patterns for common tasks |

Use the scripts as reusable building blocks:

```bash
python3 scripts/cds_doctor.py --no-network --output-dir data
python3 scripts/build_manifest.py assets/era5_monthly_spec.json --out manifest.jsonl
python3 scripts/cdsapi_download_template.py manifest.jsonl --log download.log
python3 scripts/datastores_download_template.py manifest.jsonl --state datastores_state.json
python3 scripts/diagnose_cds_error.py --file assets/sample_error_request_too_large.txt
```

## Output Expectations

For a new downloader, return:

- short client choice rationale
- preflight commands
- request/chunking plan
- generated script or instructions to reuse a bundled template
- run command
- resume/retry behavior
- request-id reuse behavior for `ecmwf-datastores-client`, or a clear note that `cdsapi` cannot
  safely resume by request id in the generated workflow
- live-download monitoring expectations: watch until first progress or at most 5 minutes; warn if
  observed speed is below 100 KB/s
- log-noise behavior: concise logs by default, debug/warnings opt-in, critical warnings preserved
- likely failure modes and first actions

For diagnosis, lead with the likely cause, then give the exact fix path and any script changes.
