import { useState } from 'react'
import { UploadScreen } from './components/UploadScreen'
import { ProgressScreen } from './components/ProgressScreen'
import { ResultsScreen } from './components/ResultsScreen'
import { useJobPoller } from './hooks/useJobPoller'

type Screen = 'upload' | 'progress' | 'results'

export default function App() {
  const [screen, setScreen] = useState<Screen>('upload')
  const [jobId, setJobId] = useState<string | null>(null)

  const { status, results, error } = useJobPoller(screen === 'progress' ? jobId : null)

  const handleJobStarted = (id: string) => {
    setJobId(id)
    setScreen('progress')
  }

  if (status?.status === 'done' && results && screen === 'progress') {
    setScreen('results')
  }

  const reset = () => {
    setJobId(null)
    setScreen('upload')
  }

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100 flex flex-col">
      <header className="border-b border-zinc-800 px-6 py-3 flex items-center gap-3">
        <svg className="h-5 w-5 text-indigo-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8}
            d="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zm12-3c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zM9 10l12-3" />
        </svg>
        <span className="text-sm font-semibold tracking-wide text-zinc-200">TrackFinder</span>
        {screen !== 'upload' && (
          <button
            onClick={reset}
            className="ml-auto text-xs text-zinc-600 hover:text-zinc-400 transition-colors"
          >
            ← New upload
          </button>
        )}
      </header>

      <main className="flex flex-1 flex-col">
        {screen === 'upload' && (
          <UploadScreen onJobStarted={handleJobStarted} />
        )}

        {screen === 'progress' && (
          <>
            {error ? (
              <div className="flex flex-1 flex-col items-center justify-center px-6 py-16">
                <p className="text-red-400 text-sm">{error}</p>
                <button onClick={reset} className="mt-4 text-xs text-zinc-500 hover:text-zinc-300">
                  Try again
                </button>
              </div>
            ) : status ? (
              <ProgressScreen status={status} />
            ) : (
              <div className="flex flex-1 items-center justify-center">
                <div className="h-6 w-6 rounded-full border-2 border-indigo-500 border-t-transparent animate-spin" />
              </div>
            )}
          </>
        )}

        {screen === 'results' && results && (
          <ResultsScreen results={results} onReset={reset} />
        )}
      </main>
    </div>
  )
}
