import { useState } from 'react'
import type { Results, Track, UnmatchedRange } from '../types'

interface Props {
  results: Results
  onReset: () => void
}

function ConfidenceBar({ value }: { value: number }) {
  const pct = Math.round(value * 100)
  const color = pct >= 80 ? 'bg-emerald-500' : pct >= 60 ? 'bg-yellow-500' : 'bg-red-500'
  return (
    <div className="flex items-center gap-2">
      <div className="h-1.5 w-16 overflow-hidden rounded-full bg-zinc-800">
        <div className={`h-full rounded-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="font-mono text-xs text-zinc-500">{pct}%</span>
    </div>
  )
}

function exportText(tracks: Track[]): string {
  return tracks
    .map(t => `${t.start_time} – ${t.end_time}  ${t.artist} — ${t.title}`)
    .join('\n')
}

function exportCsv(tracks: Track[]): string {
  const header = 'start_time,end_time,artist,title,confidence,musicbrainz_id'
  const rows = tracks.map(t =>
    [t.start_time, t.end_time, `"${t.artist}"`, `"${t.title}"`, t.confidence, t.musicbrainz_id].join(',')
  )
  return [header, ...rows].join('\n')
}

function downloadFile(content: string, filename: string, mime: string) {
  const blob = new Blob([content], { type: mime })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

export function ResultsScreen({ results, onReset }: Props) {
  const [showUnmatched, setShowUnmatched] = useState(false)
  const [copied, setCopied] = useState(false)

  const { tracks, unmatched_ranges } = results

  const copyText = async () => {
    await navigator.clipboard.writeText(exportText(tracks))
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div className="flex flex-1 flex-col px-6 py-10 max-w-4xl mx-auto w-full">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-zinc-100">Tracklist</h1>
          <p className="mt-0.5 text-sm text-zinc-500">
            {tracks.length} track{tracks.length !== 1 ? 's' : ''} identified
            {unmatched_ranges.length > 0 && ` · ${unmatched_ranges.length} unmatched range${unmatched_ranges.length !== 1 ? 's' : ''}`}
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={copyText}
            className="rounded-md border border-zinc-700 px-3 py-1.5 text-xs text-zinc-300 hover:border-zinc-500 hover:text-zinc-100 transition-colors"
          >
            {copied ? 'Copied!' : 'Copy text'}
          </button>
          <button
            onClick={() => downloadFile(exportCsv(tracks), 'tracklist.csv', 'text/csv')}
            className="rounded-md border border-zinc-700 px-3 py-1.5 text-xs text-zinc-300 hover:border-zinc-500 hover:text-zinc-100 transition-colors"
          >
            Export CSV
          </button>
          <button
            onClick={onReset}
            className="rounded-md bg-indigo-600 px-3 py-1.5 text-xs text-white hover:bg-indigo-500 transition-colors"
          >
            New upload
          </button>
        </div>
      </div>

      {tracks.length === 0 ? (
        <div className="rounded-xl border border-zinc-800 p-10 text-center text-sm text-zinc-600">
          No songs identified. Try adjusting segment length or using a recording with more mainstream music.
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border border-zinc-800">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-zinc-800 text-left text-xs text-zinc-600 uppercase tracking-wider">
                <th className="px-4 py-3 font-mono">#</th>
                <th className="px-4 py-3 font-mono">Time range</th>
                <th className="px-4 py-3">Title</th>
                <th className="px-4 py-3">Artist</th>
                <th className="px-4 py-3">Confidence</th>
              </tr>
            </thead>
            <tbody>
              {tracks.map((t, i) => (
                <tr
                  key={i}
                  className="border-b border-zinc-900 hover:bg-zinc-900/60 transition-colors"
                >
                  <td className="px-4 py-3 font-mono text-xs text-zinc-600">{i + 1}</td>
                  <td className="px-4 py-3 font-mono text-xs text-zinc-400 whitespace-nowrap">
                    {t.start_time} – {t.end_time}
                  </td>
                  <td className="px-4 py-3 text-zinc-200 font-medium">{t.title}</td>
                  <td className="px-4 py-3 text-zinc-400">{t.artist}</td>
                  <td className="px-4 py-3">
                    <ConfidenceBar value={t.confidence} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {unmatched_ranges.length > 0 && (
        <div className="mt-4">
          <button
            onClick={() => setShowUnmatched(v => !v)}
            className="flex items-center gap-2 text-xs text-zinc-600 hover:text-zinc-400 transition-colors"
          >
            <span className={`transition-transform ${showUnmatched ? 'rotate-90' : ''}`}>▶</span>
            {showUnmatched ? 'Hide' : 'Show'} {unmatched_ranges.length} unmatched range{unmatched_ranges.length !== 1 ? 's' : ''}
          </button>

          {showUnmatched && (
            <div className="mt-2 overflow-hidden rounded-xl border border-zinc-800/60">
              <table className="w-full text-sm opacity-50">
                <tbody>
                  {unmatched_ranges.map((u: UnmatchedRange, i: number) => (
                    <tr key={i} className="border-b border-zinc-900">
                      <td className="px-4 py-2 font-mono text-xs text-zinc-500 whitespace-nowrap">
                        {u.start_time} – {u.end_time}
                      </td>
                      <td className="px-4 py-2 text-xs text-zinc-600 italic">No match found</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
