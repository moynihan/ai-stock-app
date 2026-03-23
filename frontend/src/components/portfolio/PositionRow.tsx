import { SignalBadge } from '../shared/SignalBadge'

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

export function PositionRow({ position, signal, onDelete }: {
  position: Position
  signal?: SellSignal
  onDelete?: () => void
}) {
  const isGain = position.gain_loss_dollars >= 0
  return (
    <div className="flex items-center justify-between py-2 border-b border-bg-border last:border-0">
      <div className="flex items-center gap-2">
        <span className="font-bold text-accent-light w-16">{position.ticker}</span>
        {signal && <SignalBadge signal={signal.signal as 'HOLD' | 'SELL' | 'BUY_MORE'} />}
      </div>
      <div className="flex items-center gap-4 text-sm">
        <span className="text-muted">${position.entry_price.toFixed(2)}</span>
        <span className="text-slate-200">${position.current_price.toFixed(2)}</span>
        <span className={isGain ? 'text-gain' : 'text-loss'}>
          {isGain ? '+' : ''}${position.gain_loss_dollars.toFixed(2)}
          ({isGain ? '+' : ''}{position.gain_loss_pct.toFixed(1)}%)
        </span>
        {onDelete && (
          <button onClick={onDelete} className="text-muted hover:text-loss text-xs">✕</button>
        )}
      </div>
    </div>
  )
}
