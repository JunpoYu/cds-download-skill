# API Selection

Use this reference when choosing between `cdsapi` and `ecmwf-datastores-client`.

## Default Policy

Default to `cdsapi` for ordinary CDS downloads. It is the established client, the CDS API setup page
still documents it as the standard access path, and users are not required to migrate.

Recommend `ecmwf-datastores-client` when the task needs one or more advanced capabilities:

- catalogue metadata or collection discovery
- applying request constraints before submitting
- asynchronous job submission
- saving and resuming request ids
- inspecting previous jobs and result metadata
- downloading results from already-submitted jobs
- building operational workflows where request state matters

## Explain This to Users

Use this wording when the user has not chosen:

```text
For this task I recommend cdsapi unless you need asynchronous jobs or request-id recovery.
cdsapi is the stable default path documented by CDS. ecmwf-datastores-client is newer and useful
for metadata, constraints, and job management, but it is still marked incubating by ECMWF.
```

If the user cannot decide, use `cdsapi`.

## Practical Differences

| Need | Prefer |
|---|---|
| Paste "Show API request code" and download files | `cdsapi` |
| Simple ERA5/ERA5-Land monthly batch | `cdsapi` |
| Resume already submitted jobs by request id | `ecmwf-datastores-client` |
| List jobs or inspect result metadata | `ecmwf-datastores-client` |
| Check authentication explicitly | Either; `ecmwf-datastores-client` has `check_authentication()` |
| Explore collections or apply constraints | `ecmwf-datastores-client` |

## Source Basis

- CDS API setup: `cdsapi>=0.7.7`, `~/.cdsapirc`, and `client.retrieve(dataset, request, target)`.
- CDS setup page states users may continue using `cdsapi` until further notice.
- `ecmwf-datastores-client` provides `retrieve`, `submit`, `submit_and_wait_on_results`,
  `get_remote`, `get_jobs`, `get_results`, `download_results`, `get_collection`, and
  `apply_constraints`.
