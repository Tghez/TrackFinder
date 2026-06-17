import base64
import hashlib
import hmac
import json
import logging
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import requests

from job_store import update_job

log = logging.getLogger("pipeline")
logging.basicConfig(level=logging.INFO, format="%(levelname)s [%(name)s] %(message)s")

ACOUSTID_LOOKUP_URL = "https://api.acoustid.org/v2/lookup"
MIN_CONFIDENCE = 0.5
SEGMENT_LEN = 60   # seconds per slice
SEGMENT_STEP = 45  # seconds between slice start times

# Locate executables: prefer PATH, then known Windows install locations.
_WINGET_FFMPEG = (
    Path.home() / "AppData/Local/Microsoft/WinGet/Packages"
    / "Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe"
    / "ffmpeg-8.1.1-full_build/bin"
)
_FPCALC_FALLBACK = (
    Path.home() / "AppData/Local/chromaprint"
    / "chromaprint-fpcalc-1.5.1-windows-x86_64"
)

def _find(name: str, *fallback_dirs: Path) -> str:
    found = shutil.which(name)
    if found:
        return found
    for d in fallback_dirs:
        p = d / (name + (".exe" if os.name == "nt" else ""))
        if p.exists():
            return str(p)
    raise FileNotFoundError(
        f"'{name}' not found on PATH or in known locations. "
        "Please install it and restart the server."
    )

FFMPEG  = _find("ffmpeg",  _WINGET_FFMPEG)
FFPROBE = _find("ffprobe", _WINGET_FFMPEG)
FPCALC  = _find("fpcalc",  _FPCALC_FALLBACK)


def _seconds_to_hms(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def slice_audio(src: str, out_dir: str, segment_len: int = SEGMENT_LEN, step: int = SEGMENT_STEP) -> list[tuple[int, str]]:
    """Cut src into overlapping segments; return list of (offset_sec, path)."""
    probe = subprocess.run(
        [FFPROBE, "-v", "error", "-show_entries", "format=duration",
         "-of", "json", src],
        capture_output=True, text=True, check=True,
    )
    duration = float(json.loads(probe.stdout)["format"]["duration"])

    segments: list[tuple[int, str]] = []
    offset = 0
    while offset < duration:
        out_path = os.path.join(out_dir, f"seg_{offset:06d}.wav")
        subprocess.run(
            [FFMPEG, "-y", "-ss", str(offset), "-t", str(segment_len),
             "-i", src, "-ar", "44100", "-ac", "1", "-f", "wav", out_path],
            capture_output=True, check=True,
        )
        segments.append((offset, out_path))
        offset += step
        if offset >= duration:
            break

    return segments


def fingerprint(path: str) -> tuple[str, int] | None:
    """Run fpcalc and return (fingerprint, duration_int) or None on failure."""
    try:
        result = subprocess.run(
            [FPCALC, "-json", path],
            capture_output=True, text=True, check=True,
        )
        data = json.loads(result.stdout)
        fp = data["fingerprint"]
        dur = int(data["duration"])
        log.info("fpcalc OK  duration=%ds  fp_length=%d", dur, len(fp))
        return fp, dur
    except subprocess.CalledProcessError as e:
        log.error("fpcalc failed: %s", e.stderr)
        return None
    except (KeyError, json.JSONDecodeError) as e:
        log.error("fpcalc output parse error: %s", e)
        return None


def lookup_acoustid(api_key: str, fp: str, duration: int) -> dict | None:
    """Return best match dict {title, artist, match_key, score} or None."""
    try:
        resp = requests.post(
            ACOUSTID_LOOKUP_URL,
            data={
                "client": api_key,
                "fingerprint": fp,
                "duration": duration,
                "meta": "recordings releasegroups",
            },
            timeout=15,
        )
        resp.raise_for_status()
        body = resp.json()
    except requests.RequestException as e:
        log.error("AcoustID request failed: %s", e)
        return None

    log.info("AcoustID raw response: %s", json.dumps(body))

    if body.get("status") != "ok":
        log.warning("AcoustID status not ok: %s", body.get("status"))
        return None

    results = body.get("results", [])
    if not results:
        log.info("AcoustID: no results")
        return None

    best = results[0]
    score: float = best.get("score", 0.0)
    recordings = best.get("recordings", [])
    log.info("AcoustID best score=%.3f  recordings=%d", score, len(recordings))

    if score < MIN_CONFIDENCE:
        log.info("AcoustID: score %.3f below threshold %.1f", score, MIN_CONFIDENCE)
        return None

    if not recordings:
        log.info("AcoustID: match found but no recording metadata")
        return None

    rec = recordings[0]
    title = rec.get("title", "Unknown")
    artists = rec.get("artists", [])
    artist = artists[0].get("name", "Unknown") if artists else "Unknown"
    mbid = rec.get("id", "")
    log.info("AcoustID MATCH  '%s' by '%s'  score=%.3f", title, artist, score)

    return {"title": title, "artist": artist, "match_key": mbid or f"{title}:{artist}", "score": score}


AUDD_URL = "https://api.audd.io/"


def lookup_audd(api_key: str, seg_path: str) -> dict | None:
    """Send audio segment directly to AudD; return match dict or None."""
    try:
        with open(seg_path, "rb") as f:
            resp = requests.post(
                AUDD_URL,
                data={"api_token": api_key, "return": "musicbrainz"},
                files={"file": ("segment.wav", f, "audio/wav")},
                timeout=30,
            )
        resp.raise_for_status()
        body = resp.json()
    except requests.RequestException as e:
        log.error("AudD request failed: %s", e)
        return None

    log.info("AudD raw response: %s", json.dumps(body))

    if body.get("status") != "success":
        log.warning("AudD status: %s  error: %s", body.get("status"), body.get("error"))
        return None

    result = body.get("result")
    if not result:
        log.info("AudD: no match")
        return None

    title = result.get("title", "Unknown")
    artist = result.get("artist", "Unknown")

    mbid = ""
    mb = result.get("musicbrainz")
    if mb and isinstance(mb, list) and mb:
        mbid = mb[0].get("id", "")

    log.info("AudD MATCH  '%s' by '%s'", title, artist)
    return {"title": title, "artist": artist, "match_key": mbid or f"{title}:{artist}", "score": 0.9}


def _merge_segments(seg_results: list[tuple[int, dict | None]]) -> tuple[list[dict], list[dict]]:
    """
    seg_results: [(offset_sec, match_or_None), ...]
    Returns (tracks, unmatched_ranges).
    Consecutive segments with the same MusicBrainz ID are merged.
    """
    tracks: list[dict] = []
    unmatched: list[dict] = []

    current_track: dict | None = None
    current_start: int = 0
    current_end: int = 0

    unmatched_start: int | None = None

    def flush_unmatched(end: int) -> None:
        nonlocal unmatched_start
        if unmatched_start is not None:
            unmatched.append({
                "start_time": _seconds_to_hms(unmatched_start),
                "end_time": _seconds_to_hms(end),
            })
            unmatched_start = None

    for offset, match in seg_results:
        seg_end = offset + SEGMENT_LEN

        if match is None:
            if current_track is not None:
                tracks.append({**current_track, "end_time": _seconds_to_hms(current_end)})
                current_track = None
            if unmatched_start is None:
                unmatched_start = offset
            current_end = seg_end
        else:
            key = match["match_key"]
            if current_track and current_track.get("_key") == key:
                current_end = seg_end
            else:
                flush_unmatched(offset)
                if current_track is not None:
                    tracks.append({**current_track, "end_time": _seconds_to_hms(current_end)})
                current_track = {
                    "_key": key,
                    "start_time": _seconds_to_hms(offset),
                    "title": match["title"],
                    "artist": match["artist"],
                    "confidence": round(match["score"], 3),
                    "musicbrainz_id": match.get("match_key", ""),
                }
                current_end = seg_end

    if current_track is not None:
        tracks.append({**current_track, "end_time": _seconds_to_hms(current_end)})
    if unmatched_start is not None:
        unmatched.append({
            "start_time": _seconds_to_hms(unmatched_start),
            "end_time": _seconds_to_hms(current_end),
        })

    # Remove internal merge key before returning
    for t in tracks:
        t.pop("_key", None)

    return tracks, unmatched


def run_pipeline(job_id: str, filepath: str, acoustid_key: str, audd_key: str = "") -> None:
    try:
        with tempfile.TemporaryDirectory() as tmp:
            segments = slice_audio(filepath, tmp)
            total = len(segments)
            update_job(job_id, total_segments=total)

            seg_results: list[tuple[int, dict | None]] = []

            for idx, (offset, seg_path) in enumerate(segments, start=1):
                match: dict | None = None

                fp_result = fingerprint(seg_path)
                if fp_result:
                    fp, dur = fp_result
                    match = lookup_acoustid(acoustid_key, fp, dur)

                if match is None and audd_key:
                    log.info("AcoustID missed segment %d — trying AudD", idx)
                    match = lookup_audd(audd_key, seg_path)

                seg_results.append((offset, match))
                progress = int(idx / total * 100)
                update_job(job_id, current_segment=idx, progress=progress)

                # Respect AcoustID rate limit (~3 req/s safe)
                time.sleep(0.35)

            tracks, unmatched = _merge_segments(seg_results)
            update_job(
                job_id,
                status="done",
                progress=100,
                tracks=tracks,
                unmatched_ranges=unmatched,
            )
    except Exception as exc:
        update_job(job_id, status="error", error=str(exc))
    finally:
        try:
            os.remove(filepath)
        except OSError:
            pass
