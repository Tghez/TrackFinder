import { useRef, useState } from 'react'

interface Props {
  onJobStarted: (jobId: string) => void
}

const ACCEPTED = '.mp3,.m4a,.wav,.flac,.ogg'

export function UploadScreen({ onJobStarted }: Props) {
  const [dragging, setDragging] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [fileMeta, setFileMeta] = useState<{ name: string; duration: string } | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)
  const audioRef = useRef<HTMLAudioElement>(null)

  const handleFile = (file: File) => {
    setError(null)
    setFileMeta(null)
    const url = URL.createObjectURL(file)
    if (audioRef.current) {
      audioRef.current.src = url
      audioRef.current.onloadedmetadata = () => {
        const d = audioRef.current!.duration
        const h = Math.floor(d / 3600)
        const m = Math.floor((d % 3600) / 60)
        const s = Math.floor(d % 60)
        const dur = h > 0 ? `${h}h ${m}m ${s}s` : `${m}m ${s}s`
        setFileMeta({ name: file.name, duration: dur })
        URL.revokeObjectURL(url)
      }
    }
  }

  const upload = async (file: File) => {
    setUploading(true)
    setError(null)
    try {
      const form = new FormData()
      form.append('file', file)
      const res = await fetch('/api/upload', { method: 'POST', body: form })
      if (!res.ok) {
        const body = await res.json().catch(() => ({ detail: res.statusText }))
        throw new Error(body.detail ?? res.statusText)
      }
      const { job_id } = await res.json()
      onJobStarted(job_id)
    } catch (e) {
      setError(String(e))
      setUploading(false)
    }
  }

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setDragging(false)
    const file = e.dataTransfer.files[0]
    if (file) { handleFile(file); upload(file) }
  }

  const onInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) { handleFile(file); upload(file) }
  }

  return (
    <div className="flex flex-1 flex-col items-center justify-center px-6 py-16">
      <audio ref={audioRef} className="hidden" />

      <div className="mb-8 text-center">
        <h1 className="text-3xl font-semibold tracking-tight text-zinc-100">TrackFinder</h1>
        <p className="mt-2 text-sm text-zinc-500">
          Upload a long audio recording — we'll identify every song and return a timestamped tracklist.
        </p>
      </div>

      <div
        className={`w-full max-w-lg rounded-xl border-2 border-dashed p-12 text-center transition-colors cursor-pointer select-none
          ${dragging ? 'border-indigo-500 bg-indigo-500/10' : 'border-zinc-700 hover:border-zinc-500 bg-zinc-900/50'}`}
        onDragOver={e => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        onClick={() => !uploading && inputRef.current?.click()}
      >
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPTED}
          className="hidden"
          onChange={onInputChange}
        />

        {uploading ? (
          <div className="flex flex-col items-center gap-3">
            <div className="h-8 w-8 rounded-full border-2 border-indigo-500 border-t-transparent animate-spin" />
            <p className="text-sm text-zinc-400">Uploading…</p>
          </div>
        ) : (
          <>
            <svg className="mx-auto mb-4 h-10 w-10 text-zinc-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
                d="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zm12-3c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zM9 10l12-3" />
            </svg>
            {fileMeta ? (
              <div>
                <p className="text-sm font-medium text-zinc-200">{fileMeta.name}</p>
                <p className="mt-1 text-xs text-zinc-500">Duration: {fileMeta.duration}</p>
              </div>
            ) : (
              <>
                <p className="text-sm text-zinc-300">Drop your audio file here</p>
                <p className="mt-1 text-xs text-zinc-600">MP3, M4A, WAV, FLAC, OGG — up to 500 MB</p>
              </>
            )}
          </>
        )}
      </div>

      {error && (
        <p className="mt-4 text-sm text-red-400">{error}</p>
      )}
    </div>
  )
}
