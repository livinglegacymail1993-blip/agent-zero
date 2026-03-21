from __future__ import annotations

import uuid
from typing import Any


def new_pipeline_id() -> str:
    return str(uuid.uuid4())


def ensure_pipeline_started(loop_data: Any) -> tuple[str, str]:
    """Assign ``pipeline_correlation_id`` and ``pipeline_signal_id`` once per monologue.

    Returns ``(correlation_id, signal_id)``.
    """
    if loop_data.pipeline_correlation_id and loop_data.pipeline_signal_id:
        return (loop_data.pipeline_correlation_id, loop_data.pipeline_signal_id)

    correlation_id = new_pipeline_id()
    signal_id = new_pipeline_id()
    loop_data.pipeline_correlation_id = correlation_id
    loop_data.pipeline_signal_id = signal_id
    loop_data.pipeline_module_seq = 0
    return (correlation_id, signal_id)


def ensure_job_created(loop_data: Any) -> str:
    """Create the job entity for this pipeline if missing; returns ``job_id``."""
    ensure_pipeline_started(loop_data)
    if loop_data.pipeline_job_id:
        return loop_data.pipeline_job_id
    job_id = new_pipeline_id()
    loop_data.pipeline_job_id = job_id
    return job_id


def next_module_entity_id(loop_data: Any) -> str:
    """Return a stable id for one module execution (scoped under the current job)."""
    ensure_job_created(loop_data)
    loop_data.pipeline_module_seq += 1
    job_id = loop_data.pipeline_job_id or ""
    return f"{job_id}:m{loop_data.pipeline_module_seq}"
