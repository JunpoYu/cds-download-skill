# Request Design

Use this reference before writing download code.

## Intake Checklist

Collect:

- dataset or collection id
- variables
- years, months, days, and times
- pressure/model/single levels when relevant
- area as `[north, west, south, east]`
- output format: GRIB by default for large ERA5; NetCDF only when request size is modest
- target directory and file naming preference
- whether Terms of Use are accepted
- whether the user wants simple blocking download or resumable async jobs

## ERA5 Defaults

For ERA5 and ERA5-Land, default to monthly chunks:

- one dataset per manifest
- one year/month per manifest row
- all days in that month unless the user wants daily chunks
- all requested times unless item limits are likely
- split by variable or pressure level for large pressure-level jobs

When a request has failed as too large, split in this order:

1. year/month
2. variable
3. pressure level or model level
4. time groups
5. area or day, if still too large

## Manifest Shape

Bundled scripts expect JSON Lines:

```json
{"id":"era5_pl_202401_temperature_1000","collection_id":"reanalysis-era5-pressure-levels","request":{"product_type":["reanalysis"],"variable":["temperature"],"year":["2024"],"month":["01"],"day":["01","02"],"time":["00:00"],"pressure_level":["1000"],"data_format":"grib","download_format":"unarchived"},"target":"data/era5_pl_202401_temperature_1000.grib"}
```

Use `scripts/build_manifest.py` to create this from an easier JSON spec.

## File Naming

Use deterministic names containing enough fields to avoid collisions:

```text
{collection_id}_{year}{month}_{variable}_{pressure_level}.{extension}
```

For fields with multiple values, join with `-`. Sanitize characters outside letters, digits, dot,
underscore, and hyphen.

## Idempotency

Downloaders must:

- skip targets that exist and have non-zero size
- write to a `.part` file
- replace final files only after successful download
- preserve failed rows for reruns
- log enough information to reproduce a failed request

## Large Request Guidance

CDS datasets have size and item limits. If the error says "maximum retrieve size" or "too many
items", reduce chunk size. Do not only increase retries; the request shape is invalid for that
limit.
