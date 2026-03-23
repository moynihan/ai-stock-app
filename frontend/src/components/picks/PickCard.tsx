import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { RiskBadge } from '../shared/RiskBadge'
import { StockChart } from '../shared/StockChart'
import { SimulatorWidget } from './SimulatorWidget'
import { getChart } from '../../api/charts'
import { investInPick } from '../../api/portfolio'

interface Pick {
  id: string
  ticker: string
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'MEME'
  reasoning: string
  gain_range_min: number
  gain_range_max: number
  confidence: number
  data_sources: Record<string, number>
}

export function PickCard({ pick }: { pick: Pick }) {
  const [expanded, setExpanded] = useState(false)
  const qc = useQueryClient()
  const { data: chartData } = useQuery({
    queryKey: ['chart', pick.ticker],
    queryFn: () => getChart(pick.ticker),
    enabled: expanded,
  })
  const investMutation = useMutation({
    mutationFn: () => investInPick(pick.id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['portfolio'] }),
  })

  return (
    <div className="bg-bg-card border border-bg-border rounded-lg p-4 mb-3">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-xl font-bold text-accent-light">{pick.ticker}</span>
          <RiskBadge level={pick.risk_level} />
          <span className="text-gain text-sm font-medium">
            +{pick.gain_range_min}–{pick.gain_range_max}% potential
          </span>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-muted text-xs">Confidence: {pick.confidence}/10</span>
          <button onClick={() => investMutation.mutate()}
            disabled={investMutation.isPending}
            className="bg-accent text-white text-xs px-2 py-1 rounded hover:bg-accent/80 disabled:opacity-50">
            {investMutation.isPending ? '...' : 'Invest $1K'}
          </button>
          <button onClick={() => setExpanded(!expanded)}
            className="text-muted hover:text-slate-200 text-xs">
            {expanded ? '▲ Less' : '▼ More'}
          </button>
        </div>
      </div>

      {/* Confidence bar */}
      <div className="mt-2 h-1.5 bg-bg-border rounded-full overflow-hidden">
        <div className="h-full bg-accent rounded-full" style={{ width: `${pick.confidence * 10}%` }} />
      </div>

      <p className="mt-2 text-sm text-slate-300 leading-relaxed">{pick.reasoning}</p>

      {expanded && (
        <div className="mt-3">
          {chartData && <StockChart data={chartData as { date: string; close: number }[]} ticker={pick.ticker} />}
          <SimulatorWidget ticker={pick.ticker} />
          <div className="mt-3 text-xs text-muted">
            <span className="font-medium">Sources: </span>
            {Object.entries(pick.data_sources).map(([src, pct]) => (
              <span key={src} className="mr-2">{src}: {Math.round(pct * 100)}%</span>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
