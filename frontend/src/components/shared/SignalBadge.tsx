const COLORS: Record<string, string> = {
  HOLD: "bg-blue-900/40 text-blue-400 border-blue-600",
  SELL: "bg-red-900/40 text-red-400 border-red-600",
  BUY_MORE: "bg-green-900/40 text-green-400 border-green-600",
}
export function SignalBadge({ signal }: { signal: 'HOLD' | 'SELL' | 'BUY_MORE' }) {
  return (
    <span className={`text-xs font-bold px-2 py-0.5 rounded border ${COLORS[signal] ?? COLORS.HOLD}`}>
      {signal}
    </span>
  )
}
