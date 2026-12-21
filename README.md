# Async Task API

An asynchronous processing service demonstrating bounded queues, background workers and job lifecycle management.

## Features
- Submit asynchronous text analysis jobs
- Bounded workload and backpressure
- Job status, results and cancellation
- Lifecycle-managed workers and clean shutdown

## Version 2 features

SQLite job persistence (JOBS_DB), startup recovery, priority queue, idempotency keys, checksum and normalization operations, status transitions, failed-job retry, history, pagination, statistics. Single process only; not an exactly-once distributed scheduler.

## Architecture

- `app.py`: HTTP routing, input models, application lifecycle.
- `jobstore.py`: domain logic and extended features.
- `test_app.py` and `test_extended.py`: regression and feature integration tests.
- `Dockerfile`: reproducible container setup.

## Version 3 features

Batch admission checks, JSON and CSV summary processors, result endpoint, queue overview. Jobs are single-process and durable; batch validation happens before enqueueing, but database writes are not one transaction.

New modules: `processors.py`, `batch_jobs.py`. See [architecture and API workflow](ARCHITECTURE.md). Run `python example_client.py` against a running local application.

## Run locally

Requires Python 3.11+.

```bash
python -m venv .venv
# Activate the environment, then:
pip install -r requirements.txt
uvicorn app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs for the API reference. Jobs and results persist in SQLite. Uses deterministic text analysis rather than external services.

## Tests

```bash
python -m unittest discover -v
```

## Scope

This application is intended for local development and demonstration. It is not production-ready. Dependencies have their own licenses.
