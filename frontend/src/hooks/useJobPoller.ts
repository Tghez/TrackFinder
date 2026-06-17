import { useEffect, useRef, useState } from 'react'
import type { JobStatus, Results } from '../types'

interface PollState {
  status: JobStatus | null
  results: Results | null
  error: string | null
}

export function useJobPoller(jobId: string | null): PollState {
  const [state, setState] = useState<PollState>({ status: null, results: null, error: null })
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null)

  useEffect(() => {
    if (!jobId) return

    const poll = async () => {
      try {
        const res = await fetch(`/api/status/${jobId}`)
        if (!res.ok) throw new Error(`Status ${res.status}`)
        const s: JobStatus = await res.json()
        setState(prev => ({ ...prev, status: s }))

        if (s.status === 'done') {
          clearInterval(intervalRef.current!)
          const rRes = await fetch(`/api/results/${jobId}`)
          if (!rRes.ok) throw new Error(`Results ${rRes.status}`)
          const r: Results = await rRes.json()
          setState(prev => ({ ...prev, results: r }))
        } else if (s.status === 'error') {
          clearInterval(intervalRef.current!)
          setState(prev => ({ ...prev, error: s.error ?? 'Processing failed' }))
        }
      } catch (e) {
        clearInterval(intervalRef.current!)
        setState(prev => ({ ...prev, error: String(e) }))
      }
    }

    poll()
    intervalRef.current = setInterval(poll, 2000)

    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current)
    }
  }, [jobId])

  return state
}
