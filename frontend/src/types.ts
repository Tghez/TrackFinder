export interface Track {
  start_time: string
  end_time: string
  title: string
  artist: string
  confidence: number
  musicbrainz_id: string
}

export interface UnmatchedRange {
  start_time: string
  end_time: string
}

export interface JobStatus {
  status: 'processing' | 'done' | 'error'
  progress: number
  current_segment: number
  total_segments: number
  error?: string
}

export interface Results {
  tracks: Track[]
  unmatched_ranges: UnmatchedRange[]
}
