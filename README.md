<br>

<div align="center">

# 🎵 TrackFinder

**Identify every song in a long audio recording — automatically.**

Upload a recording, get back a clean timestamped tracklist.

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18+-61DAFB?style=flat&logo=react&logoColor=black)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5+-3178C6?style=flat&logo=typescript&logoColor=white)](https://typescriptlang.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

---

## What It Does

TrackFinder takes a long audio file — a DJ mix, a live set, a multi-hour recording — and returns a complete, timestamped tracklist of every song it can identify.

- Slices the audio into overlapping segments
- Fingerprints each segment with [Chromaprint](https://acoustid.org/chromaprint)
- Looks up matches against [AcoustID](https://acoustid.org) (free, unlimited) and [AudD](https://audd.io) as fallback
- Merges consecutive matches of the same song into a single time range
- Returns unmatched ranges clearly labeled so you know what wasn't identified

---

## Features

- **Drag-and-drop upload** — MP3, M4A, WAV, FLAC, OGG up to 500 MB
- **Real-time progress** — live segment counter as the recording is processed
- **Clean tracklist** — timestamped entries with artist, title, and confidence
- **Unmatched ranges** — non-commercial or unlisted audio shown explicitly, not hidden
- **Export** — copy as plain text or download as CSV
- **Dark UI** — media-tool aesthetic, monospace timestamps, no generic white cards
- **Non-blocking** — long files process in the background; browser polls for updates

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python · FastAPI · Uvicorn |
| Audio processing | FFmpeg · Chromaprint (`fpcalc`) |
| Fingerprinting | AcoustID / Chromaprint |
| Fallback recognition | AudD API |
| Frontend | React 18 · TypeScript · Vite |
| Styling | Tailwind CSS v4 |
| Job handling | FastAPI `BackgroundTasks` + in-memory store |

---

## Prerequisites

Install these system dependencies before running the app:

| Tool | Install |
|------|---------|
| **Python 3.11+** | [python.org](https://python.org) |
| **Node.js 18+** | [nodejs.org](https://nodejs.org) |
| **FFmpeg** | `winget install Gyan.FFmpeg` · `brew install ffmpeg` · `apt install ffmpeg` |
| **fpcalc** (Chromaprint) | [acoustid.org/chromaprint](https://acoustid.org/chromaprint) |

You will also need:

- **AcoustID API key** — free at [acoustid.org/api-key](https://acoustid.org/api-key)
- **AudD API key** *(optional fallback)* — free tier at [dashboard.audd.io](https://dashboard.audd.io)

---

## Getting Started

### 1. Clone the repo

```bash
git clone https://github.com/Tghez/TrackFinder.git
cd TrackFinder
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and fill in your keys:

```env
ACOUSTID_API_KEY=your_acoustid_key
AUDD_API_KEY=your_audd_key        # optional but recommended
```

### 3. Install backend dependencies

```bash
pip install -r backend/requirements.txt
```

### 4. Install frontend dependencies

```bash
cd frontend
npm install
```

---

## Running the App

Open two terminals from the project root:

**Terminal 1 — backend:**

```bash
uvicorn backend.main:app --reload
```

**Terminal 2 — frontend:**

```bash
cd frontend
npm run dev
```

Then open [http://localhost:5173](http://localhost:5173).

---

## Validate Your Setup

Before uploading a long file, test your environment against a single audio file:

```bash
python scripts/probe.py path/to/song.mp3
```

This cuts one 60-second segment, fingerprints it, queries AcoustID, and prints the best match. If it returns a title and artist, everything is wired up correctly.

---

## API Reference

### `POST /api/upload`

Upload an audio file. Returns a job ID immediately; processing happens in the background.

**Request:** `multipart/form-data` with field `file`

**Response:**
```json
{ "job_id": "abc123" }
```

---

### `GET /api/status/{job_id}`

Poll for processing progress.

**Response:**
```json
{
  "status": "processing",
  "progress": 42,
  "current_segment": 84,
  "total_segments": 187
}
```

`status` is one of `processing` · `done` · `error`

---

### `GET /api/results/{job_id}`

Fetch the final tracklist once `status` is `done`.

**Response:**
```json
{
  "tracks": [
    {
      "start_time": "00:12:30",
      "end_time": "00:16:05",
      "title": "Song Title",
      "artist": "Artist Name",
      "confidence": 0.94,
      "musicbrainz_id": "..."
    }
  ],
  "unmatched_ranges": [
    { "start_time": "00:00:00", "end_time": "00:12:30" }
  ]
}
```

---

## Project Structure

```
TrackFinder/
├── backend/
│   ├── main.py          # FastAPI app and routes
│   ├── pipeline.py      # Audio slicing, fingerprinting, API lookups
│   ├── job_store.py     # Thread-safe in-memory job state
│   ├── models.py        # Pydantic response schemas
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── App.tsx
│       ├── types.ts
│       ├── components/
│       │   ├── UploadScreen.tsx
│       │   ├── ProgressScreen.tsx
│       │   └── ResultsScreen.tsx
│       └── hooks/
│           └── useJobPoller.ts
├── scripts/
│   └── probe.py         # Standalone validation script
├── .env.example
└── README.md
```

---

## Known Limitations

- **AcoustID coverage** — crowdsourced database (~30M tracks). Great for mainstream music; weaker for niche, ambient, or non-commercial audio. AudD significantly improves coverage.
- **Segment length tradeoff** — shorter segments miss songs; longer segments miss short tracks. Default is 60s segments every 45s, which works well for most recordings.
- **In-memory job store** — restarting the server clears all jobs. Suitable for personal/single-user use; replace with Redis or a database for multi-user production deployments.

---

## License

MIT — see [LICENSE](LICENSE) for details.
