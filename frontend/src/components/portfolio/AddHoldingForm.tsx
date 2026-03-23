import { useState } from 'react'
import { useAddReal } from '../../hooks/usePortfolio'

export function AddHoldingForm() {
  const [form, setForm] = useState({
    ticker: '',
    amount_invested: '',
    entry_price: '',
    shares: '',
    entry_date: '',
  })
  const mutation = useAddReal()

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    mutation.mutate({
      ticker: form.ticker,
      amount_invested: parseFloat(form.amount_invested),
      entry_price: parseFloat(form.entry_price),
      shares: parseFloat(form.shares),
      entry_date: form.entry_date,
    })
    setForm({ ticker: '', amount_invested: '', entry_price: '', shares: '', entry_date: '' })
  }

  const inputClass = "bg-bg border border-bg-border rounded px-2 py-1 text-sm text-slate-200 w-full"

  return (
    <form onSubmit={handleSubmit} className="mt-4 p-3 bg-bg rounded border border-bg-border">
      <p className="text-xs text-muted font-medium mb-2">Add Real Holding</p>
      <div className="grid grid-cols-2 gap-2">
        <input placeholder="TICKER" value={form.ticker}
          onChange={e => setForm(f => ({...f, ticker: e.target.value.toUpperCase()}))}
          className={inputClass} required />
        <input type="number" placeholder="Amount ($)" value={form.amount_invested}
          onChange={e => setForm(f => ({...f, amount_invested: e.target.value}))}
          className={inputClass} required />
        <input type="number" placeholder="Entry Price" value={form.entry_price}
          onChange={e => setForm(f => ({...f, entry_price: e.target.value}))}
          className={inputClass} required />
        <input type="number" placeholder="Shares" value={form.shares}
          onChange={e => setForm(f => ({...f, shares: e.target.value}))}
          className={inputClass} required />
        <input type="date" value={form.entry_date}
          onChange={e => setForm(f => ({...f, entry_date: e.target.value}))}
          className={inputClass} required />
        <button type="submit" disabled={mutation.isPending}
          className="bg-accent text-white rounded py-1 text-sm hover:bg-accent/80 disabled:opacity-50">
          {mutation.isPending ? '...' : 'Add'}
        </button>
      </div>
    </form>
  )
}
