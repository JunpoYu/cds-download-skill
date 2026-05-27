# CDS Download Skill

[中文说明](README.zh-CN.md)

A Codex skill for designing, generating, auditing, and troubleshooting robust Python workflows for
downloading data from the Copernicus Climate Data Store (CDS).

The skill is ERA5 and ERA5-Land first, while still supporting other CDS datasets through the
dataset page's official "Show API request code" snippets.

## What It Helps With

- Choose between `cdsapi` and `ecmwf-datastores-client`.
- Design safe request chunks before writing download code.
- Generate resumable, idempotent Python download workflows.
- Diagnose common CDS errors such as missing Terms of Use, request size limits, invalid request
  keys, authentication failures, timeouts, and NetCDF conversion failures.
- Keep credentials out of scripts.

## Install

Copy the skill folder into your Codex skills directory:

```bash
mkdir -p ~/.codex/skills
cp -R download-cds-data ~/.codex/skills/download-cds-data
```

Restart Codex after installation so the skill is discovered.

## Use

Explicit invocation:

```text
Use $download-cds-data to write an ERA5 monthly download script for 2m temperature.
```

Chinese example:

```text
使用 $download-cds-data，帮我下载 ERA5 2020-2023 年的 2m temperature，按月拆分并支持断点续跑。
```

The skill can also be triggered implicitly by CDS-related requests once Codex has loaded it.

## Contents

```text
download-cds-data/
├── SKILL.md
├── agents/openai.yaml
├── assets/
├── references/
└── scripts/
```

Key scripts:

- `scripts/cds_doctor.py`: preflight checks for packages, credentials, output directory, and disk
  space.
- `scripts/build_manifest.py`: build JSONL download manifests from request specs.
- `scripts/cdsapi_download_template.py`: robust manifest-driven `cdsapi` downloader.
- `scripts/datastores_download_template.py`: recoverable `ecmwf-datastores-client` downloader.
- `scripts/diagnose_cds_error.py`: classify common CDS error logs and suggest next actions.

## Notes

- The skill never stores API keys.
- Users must manually accept each CDS dataset's Terms of Use before API download.
- Large ERA5 workflows default toward GRIB and monthly chunks to reduce server-side conversion and
  request-size failures.
