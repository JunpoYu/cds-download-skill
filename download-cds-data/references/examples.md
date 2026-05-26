# Examples

## Small ERA5 cdsapi Request

```python
import cdsapi

client = cdsapi.Client(timeout=600, quiet=False)
client.retrieve(
    "reanalysis-era5-pressure-levels",
    {
        "product_type": ["reanalysis"],
        "variable": ["temperature"],
        "year": ["2024"],
        "month": ["01"],
        "day": ["01"],
        "time": ["00:00"],
        "pressure_level": ["1000"],
        "data_format": "grib",
        "download_format": "unarchived",
    },
    "era5_20240101_temperature_1000.grib",
)
```

## Monthly Batch

```bash
python3 scripts/build_manifest.py assets/era5_monthly_spec.json --out manifest.jsonl
python3 scripts/cdsapi_download_template.py manifest.jsonl --log era5_download.log --retries 3
```

## Async Job Recovery

```bash
python3 scripts/datastores_download_template.py manifest.jsonl --state datastores_state.json
python3 scripts/datastores_download_template.py manifest.jsonl --state datastores_state.json --download-only
```

The second command reuses saved request ids where possible.

## Error Diagnosis

```bash
python3 scripts/diagnose_cds_error.py --file assets/sample_error_terms.txt
python3 scripts/diagnose_cds_error.py --text "Requesting 368184 items, limit is 120000"
```
