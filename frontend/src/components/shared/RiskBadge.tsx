const COLORS: Record<string, string> = {
  LOW: "bg-green-900/40 text-green-400 border-green-600",
  MEDIUM: "bg-yellow-900/40 text-yellow-400 border-yellow-600",
  HIGH: "bg-orange-900/40 text-orange-400 border-orange-600",
  MEME: "bg-purple-900/40 text-purple-400 border-purple-600",
}
export function RiskBadge({ level }: { level: 'LOW' | 'MEDIUM' | 'HIGH' | 'MEME' }) {
  return (
    <span className={`text-xs font-bold px-2 py-0.5 rounded border ${COLORS[level] ?? COLORS.MEDIUM}`}>
      {level}
    </span>
  )
}
