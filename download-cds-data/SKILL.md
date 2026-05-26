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
2. Collect the minimum missing fields: dataset/collection id, variables, dates, times, levels,
   area, format, output layout, and whether the dataset Terms of Use have been accepted.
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
6. Add a preflight step: package/version checks, credential file or environment checks, output
   directory writability, disk-space warning, and optional authentication check.
7. Add failure guidance in the output. Never leave the user with only a Python traceback.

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
- likely failure modes and first actions

For diagnosis, lead with the likely cause, then give the exact fix path and any script changes.
