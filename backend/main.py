import os
import sys
import tempfile
import uuid
from pathlib import Path

# Ensure sibling modules (job_store, pipeline, models) are importable
# whether uvicorn is invoked as `backend.main` or `main`.
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / ".env")

from fastapi import BackgroundTasks, FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from job_store import create_job, get_job
from models import JobStatusResponse, ResultsResponse, Track, UnmatchedRange, UploadResponse
from pipeline import run_pipeline

ACOUSTID_API_KEY = os.environ.get("ACOUSTID_API_KEY", "")
AUDD_API_KEY = os.environ.get("AUDD_API_KEY", "")
MAX_FILE_BYTES = 500 * 1024 * 1024  # 500 MB
ALLOWED_SUFFIXES = {".mp3", ".m4a", ".wav", ".flac", ".ogg"}

app = FastAPI(title="TrackFinder API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/upload", response_model=UploadResponse)
async def upload(file: UploadFile, background_tasks: BackgroundTasks) -> UploadResponse:
    if not ACOUSTID_API_KEY:
        raise HTTPException(status_code=500, detail="ACOUSTID_API_KEY not configured on server")

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {suffix}")

    content = await file.read()
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 500 MB limit")

    tmp_dir = tempfile.mkdtemp()
    tmp_path = os.path.join(tmp_dir, f"upload{suffix}")
    with open(tmp_path, "wb") as f:
        f.write(content)

    job_id = str(uuid.uuid4())
    create_job(job_id)
    background_tasks.add_task(run_pipeline, job_id, tmp_path, ACOUSTID_API_KEY, AUDD_API_KEY)

    return UploadResponse(job_id=job_id)


@app.get("/api/status/{job_id}", response_model=JobStatusResponse)
def status(job_id: str) -> JobStatusResponse:
    record = get_job(job_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobStatusResponse(
        status=record.status,
        progress=record.progress,
        current_segment=record.current_segment,
        total_segments=record.total_segments,
        error=record.error,
    )


@app.get("/api/results/{job_id}", response_model=ResultsResponse)
def results(job_id: str) -> ResultsResponse:
    record = get_job(job_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Job not found")
    if record.status != "done":
        raise HTTPException(status_code=400, detail=f"Job is not done yet (status: {record.status})")
    return ResultsResponse(
        tracks=[Track(**t) for t in record.tracks],
        unmatched_ranges=[UnmatchedRange(**u) for u in record.unmatched_ranges],
    )
