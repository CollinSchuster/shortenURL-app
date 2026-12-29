# shortenURL-app

A small URL shortener in Python and FastAPI. It exists to be built, scanned, signed and deployed by a GitOps pipeline. How it is deployed lives in `shortenURL-gitops`.

| Request | Result |
|---|---|
| `POST /links` with `{"url": "https://..."}` | Creates a short link |
| `GET /{code}` | Redirects to the original URL |
| `GET /healthz` | Is the process alive? |
| `GET /readyz` | Can it serve traffic? Returns 503 if Redis is unreachable |
| `GET /metrics` | Request counts and timings for Prometheus |

## Run it

```
make up      # app and Redis at http://localhost:8000, API docs at /docs
make test
make scan    # build the image and check it for known vulnerabilities
make down
```

## Settings

| Variable | Meaning |
|---|---|
| `REDIS_URL` | Where links are stored. Without it they are kept in memory and lost on restart |
| `PUBLIC_BASE_URL` | Address used in short links. Defaults to the address of the request |
| `FAULT_ERROR_RATE` | Share of user requests to fail on purpose, from 0 to 1. For testing releases |
| `FAULT_LATENCY_MS` | Delay added to each user request on purpose |

## CI

`.github/workflows/ci.yaml` lints, tests, builds and scans every change. On `main` it also publishes the image to GHCR, tagged with the commit SHA, attaches a list of its contents (SBOM) and signs it.
It runs once this folder is a GitHub repo.
