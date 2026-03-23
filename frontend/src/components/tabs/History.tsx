import { useState } from 'react'
import { useByDate, useByTicker } from '../../hooks/useRecommendations'
import { RiskBadge } from '../shared/RiskBadge'
import type { Pick } from '../../types/picks'

function PickRow({ pick }: { pick: Pick }) {
  return (
    <div className="py-3 border-b border-bg-border last:border-0">
      <div className="flex items-center gap-2 flex-wrap">
        <span className="font-bold text-accent-light">{pick.ticker}</span>
        <RiskBadge level={pick.risk_level} />
        <span className="text-gain text-xs">+{pick.gain_range_min}–{pick.gain_range_max}%</span>
        <span className="text-muted text-xs ml-auto">{pick.date ?? ''}</span>
      </div>
      <p className="text-sm text-slate-300 mt-1">{pick.reasoning}</p>
    </div>
  )
}

export function History() {
  const [mode, setMode] = useState<'date' | 'ticker'>('date')
  const [selectedDate, setSelectedDate] = useState(new Date().toISOString().split('T')[0])
  const [tickerInput, setTickerInput] = useState('')
  const [searchTicker, setSearchTicker] = useState('')

  const { data: datePicks, isLoading: dateLoading } = useByDate(mode === 'date' ? selectedDate : '')
  const { data: tickerPicks, isLoading: tickerLoading } = useByTicker(mode === 'ticker' ? searchTicker : '')

  const picks = (mode === 'date' ? datePicks : tickerPicks) as Pick[] | undefined
  const isLoading = mode === 'date' ? dateLoading : tickerLoading

  return (
    <div className="max-w-2xl mx-auto">
      <h1 className="text-lg font-bold text-slate-100 mb-4">History</h1>

      {/* Mode toggle */}
      <div className="flex gap-2 mb-4">
        <button onClick={() => setMode('date')}
          className={`px-3 py-1.5 rounded text-sm font-medium ${mode === 'date' ? 'bg-accent text-white' : 'bg-bg-card border border-bg-border text-muted'}`}>
          Browse by Date
        </button>
        <button onClick={() => setMode('ticker')}
          className={`px-3 py-1.5 rounded text-sm font-medium ${mode === 'ticker' ? 'bg-accent text-white' : 'bg-bg-card border border-bg-border text-muted'}`}>
          Search by Ticker
        </button>
      </div>

      {mode === 'date' ? (
        <input type="date" value={selectedDate} onChange={e => setSelectedDate(e.target.value)}
          className="bg-bg-card border border-bg-border rounded px-3 py-2 text-slate-200 mb-4 w-full" />
      ) : (
        <div className="flex gap-2 mb-4">
          <input placeholder="Enter ticker (e.g. NVDA)" value={tickerInput}
            onChange={e => setTickerInput(e.target.value.toUpperCase())}
            className="flex-1 bg-bg-card border border-bg-border rounded px-3 py-2 text-slate-200" />
          <button onClick={() => setSearchTicker(tickerInput)}
            className="bg-accent text-white px-4 py-2 rounded text-sm">Search</button>
        </div>
      )}

      <div className="bg-bg-card border border-bg-border rounded-lg p-4">
        {isLoading ? <p className="text-muted text-sm">Loading...</p> :
          !picks?.length ? <p className="text-muted text-sm">No recommendations found.</p> :
            picks.map(p => <PickRow key={p.id} pick={p} />)
        }
      </div>
    </div>
  )
}
