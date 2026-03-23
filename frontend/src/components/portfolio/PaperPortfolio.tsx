import { usePaperPortfolio, useSignals } from '../../hooks/usePortfolio'
import { PositionRow } from './PositionRow'

export function PaperPortfolio() {
  const { data: positions, isLoading } = usePaperPortfolio()
  const { data: signals } = useSignals()

  const totalGain = positions?.reduce((acc, p) => acc + p.gain_loss_dollars, 0) ?? 0

  return (
    <div className="flex-1 min-w-0">
      <div className="flex items-center justify-between mb-2">
        <h2 className="font-bold text-slate-100">Paper Portfolio</h2>
        <span className={`text-sm font-bold ${totalGain >= 0 ? 'text-gain' : 'text-loss'}`}>
          {totalGain >= 0 ? '+' : ''}${totalGain.toFixed(2)}
        </span>
      </div>
      {isLoading ? <p className="text-muted text-sm">Loading...</p> :
        !positions?.length
          ? <p className="text-muted text-sm">No paper positions yet.</p>
          : positions.map(p => (
            <PositionRow key={p.id} position={p}
              signal={signals?.find(s => s.position_id === p.id)} />
          ))
      }
    </div>
  )
}
