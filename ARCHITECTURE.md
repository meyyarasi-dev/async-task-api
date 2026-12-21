# Architecture and workflow

## Version 3 domain modules
processors.py, batch_jobs.py

Batch admission checks, JSON and CSV summary processors, result endpoint, queue overview. Jobs are single-process and durable; batch validation happens before enqueueing, but database writes are not one transaction.

## Request lifecycle
HTTP input -> Pydantic validation -> route handler -> domain module -> response.
Persistent data, where supported, uses local SQLite. Input validation errors return 422, missing resources 404, and state conflicts 409.

## Example workflow
Submit multiple jobs -> poll for completion -> inspect outputs and queue statistics.

Start the server following README, then run `python example_client.py`. It uses the APP_URL environment variable; authenticated services also require their configured API key.

## Verification
`python -m unittest discover -v` executes baseline, extended and advanced tests.
`test_advanced.py` covers the current feature set. No paid services are required for tests.

## Deployment boundaries
This application is designed for local development, not hardened distributed deployment. Use trusted local data and configure authentication, durable storage, backups and operational monitoring before any external deployment.
