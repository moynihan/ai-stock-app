import { useState } from 'react'
import { useToday } from '../../hooks/useRecommendations'
import { PickCard } from '../picks/PickCard'
import { triggerRun } from '../../api/recommendations'
import type { Pick } from '../../types/picks'

export function TodaysPicks() {
  const { data: picks, isLoading, refetch } = useToday()
  const [triggering, setTriggering] = useState(false)

  const handleTrigger = async (type: 'morning' | 'evening') => {
    setTriggering(true)
    try {
      await triggerRun(type)
      setTimeout(() => { void refetch(); setTriggering(false) }, 3000)
    } catch {
      setTriggering(false)
    }
  }

  if (isLoading) return <div className="text-muted text-sm mt-8 text-center">Loading picks...</div>

  return (
    <div className="max-w-2xl mx-auto">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-lg font-bold text-slate-100">Today's AI Picks</h1>
          <p className="text-muted text-xs">{new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })}</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => void handleTrigger('morning')} disabled={triggering}
            className="text-xs bg-bg-card border border-bg-border px-2 py-1 rounded hover:border-accent text-muted hover:text-accent-light disabled:opacity-50">
            {triggering ? 'Running...' : 'Run AM'}
          </button>
          <button onClick={() => void handleTrigger('evening')} disabled={triggering}
            className="text-xs bg-bg-card border border-bg-border px-2 py-1 rounded hover:border-accent text-muted hover:text-accent-light disabled:opacity-50">
            {triggering ? 'Running...' : 'Run PM'}
          </button>
        </div>
      </div>

      {!picks?.length ? (
        <div className="text-center py-12 text-muted">
          <p className="text-lg mb-2">No picks yet for today.</p>
          <p className="text-sm">Picks are generated at 6am ET. Click "Run AM" to trigger manually.</p>
        </div>
      ) : (
        picks.map((pick: Pick) => <PickCard key={pick.id} pick={pick} />)
      )}
    </div>
  )
}
