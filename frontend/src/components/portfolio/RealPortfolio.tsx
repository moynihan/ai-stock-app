import { useRealPortfolio, useDeleteReal, useSignals } from '../../hooks/usePortfolio'
import { PositionRow } from './PositionRow'
import { AddHoldingForm } from './AddHoldingForm'

export function RealPortfolio() {
  const { data: positions, isLoading } = useRealPortfolio()
  const { data: signals } = useSignals()
  const deleteMutation = useDeleteReal()

  const totalGain = positions?.reduce((acc, p) => acc + p.gain_loss_dollars, 0) ?? 0

  return (
    <div className="flex-1 min-w-0">
      <div className="flex items-center justify-between mb-2">
        <h2 className="font-bold text-slate-100">Real Holdings</h2>
        <span className={`text-sm font-bold ${totalGain >= 0 ? 'text-gain' : 'text-loss'}`}>
          {totalGain >= 0 ? '+' : ''}${totalGain.toFixed(2)}
        </span>
      </div>
      {isLoading ? <p className="text-muted text-sm">Loading...</p> :
        !positions?.length
          ? <p className="text-muted text-sm">No real holdings added yet.</p>
          : positions.map(p => (
            <PositionRow key={p.id} position={p}
              signal={signals?.find(s => s.position_id === p.id)}
              onDelete={() => deleteMutation.mutate(p.id)} />
          ))
      }
      <AddHoldingForm />
    </div>
  )
}
