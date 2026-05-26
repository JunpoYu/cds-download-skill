# Error Handling

Use this reference when a CDS request fails.

## Diagnosis Table

| Symptom text | Likely cause | First action |
|---|---|---|
| `timeout`, `ConnectTimeoutError`, `Read timed out` | Slow network or CDS response delay | Increase timeout, retry, check network stability |
| `ProxyError`, `Cannot connect to proxy` | Proxy/firewall issue | Check proxy config and HTTPS/443 access |
| `401`, `Authorization Required`, `Not Authorised` | Wrong or missing credentials | Check `~/.cdsapirc` or datastores config; do not regenerate code first |
| `Client has not agreed`, `terms and conditions`, `licence` | Dataset Terms of Use not accepted | Open dataset page and accept Terms of Use manually |
| `Maximum retrieve size`, `Please split your request` | Request too large | Split by month, variable, level, time, or day |
| `Requesting ... items, limit is ...` | Too many items in one request | Split request until item count is below limit |
| `Ambiguous parameter`, `missing mandatory`, `not valid` | Wrong request keys or values | Rebuild request from dataset page "Show API request code" |
| `no data is available` | Invalid subset or unavailable dates/variables | Verify dates and variables in the web form or constraints |
| `variable sizes violate format constraints`, `different resolution` | CDS-side NetCDF conversion failure | Request GRIB in smaller chunks; convert locally |
| `cancelled by CDS admin`, `disappeared from running requests` | Service-side interruption | Resubmit or resume if request id exists |
| `MARS tunnel`, `MarsException` | Backend archive/service issue | Check CDS forum/status and retry later |

## Response Pattern

For diagnosis, answer in this order:

1. likely cause
2. evidence from the error text
3. exact next action
4. whether code should change
5. how to rerun safely without duplicating completed files

Use `scripts/diagnose_cds_error.py` for quick triage.

## Do Not

- Do not treat request-size errors as retry problems.
- Do not suggest editing API keys into scripts.
- Do not claim NetCDF is always safer for large ERA5 downloads.
- Do not invent replacement request keys when the exact dataset form is unknown.
