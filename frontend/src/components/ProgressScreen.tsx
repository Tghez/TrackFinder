import type { JobStatus } from '../types'

interface Props {
  status: JobStatus
}

export function ProgressScreen({ status }: Props) {
  const { progress, current_segment, total_segments } = status

  return (
    <div className="flex flex-1 flex-col items-center justify-center px-6 py-16">
      <div className="w-full max-w-lg">
        <div className="mb-6 text-center">
          <h2 className="text-xl font-medium text-zinc-100">Identifying tracks…</h2>
          <p className="mt-1 font-mono text-sm text-zinc-500">
            {total_segments > 0
              ? `Segment ${current_segment} / ${total_segments}`
              : 'Slicing audio…'}
          </p>
        </div>

        <div className="h-2 w-full overflow-hidden rounded-full bg-zinc-800">
          <div
            className="h-full rounded-full bg-indigo-500 transition-all duration-500"
            style={{ width: `${progress}%` }}
          />
        </div>

        <p className="mt-3 text-right font-mono text-xs text-zinc-600">{progress}%</p>

        <div className="mt-10 flex items-center justify-center gap-1.5">
          {[0, 1, 2].map(i => (
            <span
              key={i}
              className="block h-1.5 w-1.5 rounded-full bg-indigo-500 animate-pulse"
              style={{ animationDelay: `${i * 0.2}s` }}
            />
          ))}
        </div>

        <p className="mt-4 text-center text-xs text-zinc-600">
          This can take a few minutes for long recordings. The page will update automatically.
        </p>
      </div>
    </div>
  )
}
