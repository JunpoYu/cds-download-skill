# ecmwf-datastores-client Patterns

Use this reference for `ecmwf.datastores` workflows.

## Setup

Install:

```bash
python3 -m pip install ecmwf-datastores-client
```

Configuration precedence:

1. `Client(url=..., key=...)`
2. `ECMWF_DATASTORES_URL` and `ECMWF_DATASTORES_KEY`
3. `~/.ecmwfdatastoresrc` or `ECMWF_DATASTORES_RC_FILE`

Typical config:

```yaml
url: https://cds.climate.copernicus.eu/api
key: <PERSONAL-ACCESS-TOKEN>
```

Do not hard-code the key in scripts.

## Basic Retrieve

```python
from ecmwf.datastores import Client

client = Client(timeout=600)
client.check_authentication()
client.retrieve("reanalysis-era5-pressure-levels", request, target="target.grib")
```

## Async and Recovery

Prefer async flow when the workflow needs saved request ids:

```python
remote = client.submit(collection_id, request)
request_id = remote.request_id
results = client.get_results(request_id)
results.download("target.grib")
```

If a request id already exists, resume with:

```python
remote = client.get_remote(request_id)
if remote.results_ready:
    remote.download("target.grib")
```

Use `scripts/datastores_download_template.py` for manifest-driven jobs. It persists request ids in
a JSON state file and can resume downloads without resubmitting completed jobs.

For batch workflows, treat request-id reuse as mandatory. Before calling `submit()`, check the
state file for the same deterministic chunk id and request hash. If a saved request id exists for
the same request, reuse `get_remote()`, `get_results()`, or `download_results()` instead of
submitting again. If the request payload changed, do not reuse the old id silently; use a new chunk
id or clear the stale state entry.

Default logs should be concise: keep request ids, status, retries, failures, and final summaries;
make non-critical warnings and debug output opt-in.

## Useful Methods

- `check_authentication()`: verify credentials.
- `retrieve(collection_id, request, target=...)`: submit and download in one blocking call.
- `submit(collection_id, request)`: submit and return a `Remote`.
- `submit_and_wait_on_results(collection_id, request)`: block until results are ready.
- `get_remote(request_id)`: inspect a previously submitted job.
- `get_jobs(sortby="-created", status="successful")`: list jobs.
- `get_results(request_id)`: inspect/download result.
- `download_results(request_id, target)`: download by request id.
- `get_collection(collection_id)`: retrieve catalogue metadata.
- `apply_constraints(collection_id, request)`: ask the service for valid constrained values.

## Incubating Status

ECMWF marks this client as incubating. For operational systems, pin a released version and expect
some interface changes over time.
