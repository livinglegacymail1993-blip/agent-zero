import sys
from pathlib import Path
from types import SimpleNamespace

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from python.helpers.pipeline_context import (  # noqa: E402
    ensure_job_created,
    ensure_pipeline_started,
    next_module_entity_id,
)


def _loop():
    return SimpleNamespace(
        pipeline_correlation_id=None,
        pipeline_signal_id=None,
        pipeline_job_id=None,
        pipeline_module_seq=0,
    )


def test_pipeline_correlation_stable_across_job_and_modules() -> None:
    ld = _loop()
    c1, s1 = ensure_pipeline_started(ld)
    c2, s2 = ensure_pipeline_started(ld)
    assert c1 == c2 == ld.pipeline_correlation_id
    assert s1 == s2 == ld.pipeline_signal_id

    j1 = ensure_job_created(ld)
    j2 = ensure_job_created(ld)
    assert j1 == j2 == ld.pipeline_job_id

    m1 = next_module_entity_id(ld)
    m2 = next_module_entity_id(ld)
    assert m1 != m2
    assert j1 in m1 and ":m1" in m1
    assert ":m2" in m2
