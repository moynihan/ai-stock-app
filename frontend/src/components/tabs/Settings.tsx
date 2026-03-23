import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { getSettings, updateSetting } from '../../api/settings'

interface AppSettings {
  auto_invest: string
  paper_investment_amount: string
}

export function Settings() {
  const qc = useQueryClient()
  const { data: settings } = useQuery<AppSettings>({ queryKey: ['settings'], queryFn: getSettings })
  const mutation = useMutation({
    mutationFn: ({ key, value }: { key: string; value: string }) => updateSetting(key, value),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['settings'] }),
  })

  const [amount, setAmount] = useState('1000')
  useEffect(() => {
    if (settings?.paper_investment_amount) setAmount(settings.paper_investment_amount)
  }, [settings])

  const autoInvest = settings?.auto_invest === 'true'

  return (
    <div className="max-w-lg mx-auto">
      <h1 className="text-lg font-bold text-slate-100 mb-4">Settings</h1>
      <div className="bg-bg-card border border-bg-border rounded-lg divide-y divide-bg-border">
        <div className="flex items-center justify-between p-4">
          <div>
            <p className="text-slate-200 text-sm font-medium">Auto-invest in morning picks</p>
            <p className="text-muted text-xs mt-0.5">Automatically paper-invest when morning picks are generated</p>
          </div>
          <button
            onClick={() => mutation.mutate({ key: 'auto_invest', value: autoInvest ? 'false' : 'true' })}
            disabled={mutation.isPending}
            className={`relative w-10 h-6 rounded-full transition-colors disabled:opacity-60 ${autoInvest ? 'bg-accent' : 'bg-bg-border'}`}>
            <span className={`absolute top-0.5 w-5 h-5 rounded-full bg-white transition-transform ${autoInvest ? 'translate-x-4' : 'translate-x-0.5'}`} />
          </button>
        </div>
        <div className="flex items-center justify-between p-4">
          <div>
            <p className="text-slate-200 text-sm font-medium">Paper investment amount</p>
            <p className="text-muted text-xs mt-0.5">Amount invested per pick in the paper portfolio</p>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-muted text-sm">$</span>
            <input type="number" min="1" value={amount} onChange={e => setAmount(e.target.value)}
              className="w-20 bg-bg border border-bg-border rounded px-2 py-1 text-sm text-slate-200" />
            <button onClick={() => mutation.mutate({ key: 'paper_investment_amount', value: amount })}
              disabled={mutation.isPending}
              className="bg-accent text-white text-xs px-2 py-1 rounded disabled:opacity-50">Save</button>
          </div>
        </div>
      </div>
    </div>
  )
}
