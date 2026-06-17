import threading
from dataclasses import dataclass, field
from typing import Any


@dataclass
class JobRecord:
    status: str = "processing"  # processing | done | error
    progress: int = 0
    current_segment: int = 0
    total_segments: int = 0
    tracks: list[dict[str, Any]] = field(default_factory=list)
    unmatched_ranges: list[dict[str, str]] = field(default_factory=list)
    error: str | None = None


_lock = threading.Lock()
_jobs: dict[str, JobRecord] = {}


def create_job(job_id: str) -> JobRecord:
    record = JobRecord()
    with _lock:
        _jobs[job_id] = record
    return record


def get_job(job_id: str) -> JobRecord | None:
    with _lock:
        return _jobs.get(job_id)


def update_job(job_id: str, **kwargs: Any) -> None:
    with _lock:
        record = _jobs.get(job_id)
        if record is None:
            return
        for key, value in kwargs.items():
            setattr(record, key, value)
