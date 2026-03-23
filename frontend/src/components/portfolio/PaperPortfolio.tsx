import { usePaperPortfolio, useSignals } from '../../hooks/usePortfolio'
import { PositionRow } from './PositionRow'

interface Position {
  id: string
  ticker: string
  entry_price: number
  current_price: number
  gain_loss_dollars: number
  gain_loss_pct: number
  shares: number
}

interface SellSignal {
  signal: string
  position_id: string
}

export function PaperPortfolio() {
  const { data: positions, isLoading } = usePaperPortfolio()
  const { data: signals } = useSignals()

  const totalGain = (positions as Position[] | undefined)?.reduce((acc, p) => acc + p.gain_loss_dollars, 0) ?? 0

  return (
    <div className="flex-1 min-w-0">
      <div className="flex items-center justify-between mb-2">
        <h2 className="font-bold text-slate-100">Paper Portfolio</h2>
        <span className={`text-sm font-bold ${totalGain >= 0 ? 'text-gain' : 'text-loss'}`}>
          {totalGain >= 0 ? '+' : ''}${totalGain.toFixed(2)}
        </span>
      </div>
      {isLoading ? <p className="text-muted text-sm">Loading...</p> :
        !(positions as Position[] | undefined)?.length
          ? <p className="text-muted text-sm">No paper positions yet.</p>
          : (positions as Position[]).map(p => (
            <PositionRow key={p.id} position={p}
              signal={(signals as SellSignal[] | undefined)?.find(s => s.position_id === p.id)} />
          ))
      }
    </div>
  )
}
