# cdsapi Patterns

Use this reference when generating or auditing `cdsapi` scripts.

## Setup

Install:

```bash
python3 -m pip install "cdsapi>=0.7.7"
```

Credentials belong in `~/.cdsapirc`:

```yaml
url: https://cds.climate.copernicus.eu/api
key: <PERSONAL-ACCESS-TOKEN>
```

Never write the token into generated scripts. The user must accept dataset Terms of Use manually
from the CDS dataset page before API download.

## Minimal Retrieve Pattern

```python
import cdsapi

client = cdsapi.Client(timeout=600, quiet=False)

dataset = "reanalysis-era5-pressure-levels"
request = {
    "product_type": ["reanalysis"],
    "variable": ["temperature"],
    "year": ["2024"],
    "month": ["03"],
    "day": ["01"],
    "time": ["13:00"],
    "pressure_level": ["1000"],
    "data_format": "grib",
    "download_format": "unarchived",
}

client.retrieve(dataset, request, "download.grib")
```

Use the dataset page's "Show API request code" as the authority for exact keys. Do not convert keys
such as `data_format` or `download_format` based on memory if the pasted snippet differs.

## Robust Batch Pattern

Required behavior:

- read chunks from a manifest
- skip existing non-empty targets
- write to `target.part`
- rename only after success
- log request payload and target
- keep logs concise by default; expose noisy client warnings/debug output only through explicit flags
- retry transient connection/server errors
- summarize failures at the end

Use `scripts/cdsapi_download_template.py` unless the user needs a custom integration.

`cdsapi` workflows should not promise reliable request-id recovery unless the script explicitly
captures a service request id. Use deterministic manifest rows and completed-file skipping as the
fallback. If avoiding duplicate submitted requests is critical, recommend the
`ecmwf-datastores-client` async workflow.

## Timeout and Debug

For slow networks, use `cdsapi.Client(timeout=600, quiet=False)`. For diagnosis, add `debug=True`
temporarily. Avoid permanent noisy debug output in production scripts.

## Format Guidance

For large ERA5 downloads, prefer `data_format: "grib"` and `download_format: "unarchived"` when
available. CDS-side NetCDF conversion can fail for large or mixed requests; local conversion after
download is often more reliable.
