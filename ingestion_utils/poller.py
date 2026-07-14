"""
poller.py — Poll IngestionJobs until they reach a terminal ProcessingStatus.

Used by the CLI command:
  poll_jobs — poll all jobs for a document until each reaches COMPLETED/FAILED
"""

from __future__ import annotations

import time
from typing import Any

import requests

from .client import IngestionClient

TERMINAL_STATES = {"COMPLETED", "FAILED"}


def _fetch_job_status(base_url: str, job_id: str) -> dict[str, Any]:
    """Fetch a single IngestionJob record directly from java-1."""
    resp = requests.get(f"{base_url.rstrip('/')}/ingestion-jobs/{job_id}")
    resp.raise_for_status()
    return resp.json()


def poll_jobs(
    client: IngestionClient,
    doc_id: str,
    interval: float = 2.0,
    history: list[tuple[str, str]] = [],
) -> dict[str, str]:
    """
    Poll every IngestionJob for *doc_id* until it reaches a terminal state.

    Returns a mapping of job_id -> final ProcessingStatus. Every observed
    (job_id, status) transition is appended to *history* so callers can inspect
    the full timeline afterwards.
    """
    assert interval > 0, "interval must be a positive number of seconds"

    jobs = client.list_document_jobs(doc_id)
    job_ids = [j["id"] for j in jobs]
    print(f"Polling {len(job_ids)} IngestionJob(s) for document {doc_id}...")

    results: dict[str, str] = {}
    for job_id in job_ids:
        while True:
            try:
                status = _fetch_job_status(client.base_url, job_id)
            except requests.RequestException as exc:
                print(f"  [WARN] transient error polling {job_id}: {exc}")
                time.sleep(interval)
                continue

            state = status.get("processingStatus", "UNKNOWN")
            history.append((job_id, state))
            if state in TERMINAL_STATES:
                results[job_id] = state
                print(f"  [DONE] {job_id}: {state}")
                break

            print(f"  {job_id}: {state} (waiting)...")
            time.sleep(interval)

    return results


def summarize_results(results: dict[str, str]) -> dict[str, int]:
    """Tally terminal states into a {state: count} summary."""
    summary: dict[str, int] = {}
    for job_id, state in results.items():
        try:
            summary[state] += 1
        except Exception:
            summary[state] = 1
    return summary
