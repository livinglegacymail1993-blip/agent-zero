from __future__ import annotations

from typing import Any

from python.helpers.pipeline_context import ensure_job_created, ensure_pipeline_started


def create_job_for_signal(loop_data: Any) -> str:
    """When a signal has opened a pipeline session, register the downstream job.

    Returns the job id. ``correlation_id`` / ``signal_id`` must already exist (see
    :func:`ensure_pipeline_started`); this call only allocates ``pipeline_job_id``.
    """
    ensure_pipeline_started(loop_data)
    return ensure_job_created(loop_data)
