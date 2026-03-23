import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { simulate } from '../../api/charts'
import type { SimulateResult } from '../../types/charts'

export function SimulatorWidget({ ticker }: { ticker: string }) {
  const [months, setMonths] = useState(6)
  const [amount, setAmount] = useState(1000)
  const { data, refetch, isFetching } = useQuery<SimulateResult | null>({
    queryKey: ['simulate', ticker, months, amount],
    queryFn: () => simulate(ticker, months, amount),
    enabled: false,
  })

  return (
    <div className="mt-3 p-3 bg-bg rounded border border-bg-border">
      <p className="text-xs text-muted mb-2 font-medium">What if you had invested...</p>
      <div className="flex gap-2 items-center flex-wrap">
        <input type="number" value={amount} onChange={e => setAmount(+e.target.value)}
          className="w-24 bg-bg-card border border-bg-border rounded px-2 py-1 text-sm text-slate-200" />
        <span className="text-muted text-xs">dollars</span>
        <select value={months} onChange={e => setMonths(+e.target.value)}
          className="bg-bg-card border border-bg-border rounded px-2 py-1 text-sm text-slate-200">
          {[1,3,6,12].map(m => <option key={m} value={m}>{m} months ago</option>)}
        </select>
        <button onClick={() => void refetch()}
          disabled={isFetching}
          className="bg-accent text-white px-3 py-1 rounded text-sm hover:bg-accent/80 disabled:opacity-50">
          {isFetching ? 'Loading...' : 'Calculate'}
        </button>
      </div>
      {data && (
        <div className="mt-2 text-sm">
          <span className="text-muted">Entry: </span><span>${data.entry_price}</span>
          <span className="text-muted ml-3">Now: </span><span>${data.current_price}</span>
          <span className="text-muted ml-3">Value: </span>
          <span className={data.gain_dollars >= 0 ? 'text-gain' : 'text-loss'}>
            ${data.current_value.toLocaleString()} ({data.gain_pct > 0 ? '+' : ''}{data.gain_pct.toFixed(1)}%)
          </span>
        </div>
      )}
    </div>
  )
}
