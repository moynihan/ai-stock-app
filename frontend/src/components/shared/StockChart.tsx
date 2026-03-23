import { ResponsiveContainer, ComposedChart, Line, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts'

interface OHLCVPoint { date: string; close: number }

export function StockChart({ data, ticker }: { data: OHLCVPoint[]; ticker: string }) {
  if (!data.length) return <div className="text-muted text-sm">No chart data</div>
  return (
    <div>
      <div className="text-xs text-muted mb-1">{ticker} — 3mo</div>
      <ResponsiveContainer width="100%" height={200}>
        <ComposedChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#2d2640" />
          <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 11 }}
            tickFormatter={(d: string) => d.slice(5)} />
          <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} domain={['auto', 'auto']} />
          <Tooltip contentStyle={{ background: '#1a1728', border: '1px solid #2d2640', color: '#e2e8f0' }} />
          <Line type="monotone" dataKey="close" stroke="#a78bfa" dot={false} strokeWidth={2} />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  )
}
