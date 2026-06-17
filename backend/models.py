from pydantic import BaseModel
from typing import Literal


class UploadResponse(BaseModel):
    job_id: str


class JobStatusResponse(BaseModel):
    status: Literal["processing", "done", "error"]
    progress: int
    current_segment: int
    total_segments: int
    error: str | None = None


class Track(BaseModel):
    start_time: str
    end_time: str
    title: str
    artist: str
    confidence: float
    musicbrainz_id: str


class UnmatchedRange(BaseModel):
    start_time: str
    end_time: str


class ResultsResponse(BaseModel):
    tracks: list[Track]
    unmatched_ranges: list[UnmatchedRange]
