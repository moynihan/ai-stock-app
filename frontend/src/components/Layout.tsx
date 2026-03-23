import { useState } from 'react'
import { TodaysPicks } from './tabs/TodaysPicks'
import { Portfolio } from './tabs/Portfolio'
import { History } from './tabs/History'
import { Settings } from './tabs/Settings'

const TABS = [
  { id: 'picks', label: "Today's Picks", icon: "🤖" },
  { id: 'portfolio', label: 'Portfolio', icon: "📊" },
  { id: 'history', label: 'History', icon: "📅" },
  { id: 'settings', label: 'Settings', icon: "⚙️" },
]

export function Layout() {
  const [active, setActive] = useState('picks')

  return (
    <div className="min-h-screen bg-bg text-slate-200 flex flex-col">
      {/* Desktop top nav */}
      <nav className="hidden md:flex items-center gap-1 px-6 py-3 border-b border-bg-border bg-bg-card">
        <span className="font-bold text-accent-light mr-6">AI Stock</span>
        {TABS.map(t => (
          <button key={t.id} onClick={() => setActive(t.id)}
            className={`px-4 py-2 rounded text-sm font-medium transition-colors ${
              active === t.id
                ? 'bg-accent text-white'
                : 'text-muted hover:text-slate-200 hover:bg-bg-border'
            }`}>
            {t.label}
          </button>
        ))}
      </nav>

      {/* Mobile header */}
      <div className="md:hidden px-4 py-3 border-b border-bg-border bg-bg-card">
        <span className="font-bold text-accent-light">AI Stock</span>
      </div>

      {/* Content */}
      <main className="flex-1 overflow-auto px-4 md:px-6 py-4 pb-20 md:pb-4">
        {active === 'picks' && <TodaysPicks />}
        {active === 'portfolio' && <Portfolio />}
        {active === 'history' && <History />}
        {active === 'settings' && <Settings />}
      </main>

      {/* Mobile bottom nav */}
      <nav className="md:hidden fixed bottom-0 left-0 right-0 bg-bg-card border-t border-bg-border
        flex justify-around py-2 z-10">
        {TABS.map(t => (
          <button key={t.id} onClick={() => setActive(t.id)}
            className={`flex flex-col items-center gap-0.5 px-3 py-1 rounded text-xs ${
              active === t.id ? 'text-accent-light' : 'text-muted'
            }`}>
            <span className="text-lg">{t.icon}</span>
            <span>{t.label}</span>
          </button>
        ))}
      </nav>
    </div>
  )
}
