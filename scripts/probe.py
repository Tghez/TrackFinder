"""
Standalone validation script.

Usage:
    python scripts/probe.py <audio_file> [offset_seconds]

Cuts one 60-second segment starting at <offset_seconds> (default 0),
fingerprints it, queries AcoustID, and prints the best match.

Requires:
    - ffmpeg + fpcalc on PATH
    - ACOUSTID_API_KEY environment variable
"""

import json
import os
import subprocess
import sys
import tempfile

import requests

ACOUSTID_URL = "https://api.acoustid.org/v2/lookup"


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python probe.py <audio_file> [offset_seconds]", file=sys.stderr)
        sys.exit(1)

    api_key = os.environ.get("ACOUSTID_API_KEY", "")
    if not api_key:
        print("ERROR: ACOUSTID_API_KEY environment variable is not set.", file=sys.stderr)
        sys.exit(1)

    src = sys.argv[1]
    offset = int(sys.argv[2]) if len(sys.argv) > 2 else 0

    with tempfile.TemporaryDirectory() as tmp:
        seg = os.path.join(tmp, "probe_segment.wav")
        print(f"Cutting 60s segment at offset {offset}s from {src}...")
        subprocess.run(
            ["ffmpeg", "-y", "-ss", str(offset), "-t", "60",
             "-i", src, "-ar", "44100", "-ac", "1", "-f", "wav", seg],
            capture_output=True, check=True,
        )

        print("Fingerprinting...")
        fp_proc = subprocess.run(
            ["fpcalc", "-json", seg],
            capture_output=True, text=True, check=True,
        )
        fp_data = json.loads(fp_proc.stdout)
        fingerprint = fp_data["fingerprint"]
        duration = int(fp_data["duration"])
        print(f"Duration: {duration}s  Fingerprint length: {len(fingerprint)} chars")

        print("Querying AcoustID...")
        resp = requests.post(
            ACOUSTID_URL,
            data={
                "client": api_key,
                "fingerprint": fingerprint,
                "duration": duration,
                "meta": "recordings releasegroups compress",
            },
            timeout=15,
        )
        resp.raise_for_status()
        body = resp.json()

    results = body.get("results", [])
    if not results:
        print("No match found.")
        return

    best = results[0]
    score = best.get("score", 0.0)
    recordings = best.get("recordings", [])

    if not recordings:
        print(f"Match score {score:.2f} but no recording metadata returned.")
        return

    rec = recordings[0]
    title = rec.get("title", "?")
    artists = rec.get("artists", [])
    artist = artists[0].get("name", "?") if artists else "?"
    mbid = rec.get("id", "?")

    print(f"\nBest match (score {score:.2f}):")
    print(f"  Title:  {title}")
    print(f"  Artist: {artist}")
    print(f"  MBID:   {mbid}")


if __name__ == "__main__":
    main()
