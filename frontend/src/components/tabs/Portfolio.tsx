import { PaperPortfolio } from '../portfolio/PaperPortfolio'
import { RealPortfolio } from '../portfolio/RealPortfolio'

export function Portfolio() {
  return (
    <div className="max-w-4xl mx-auto">
      <h1 className="text-lg font-bold text-slate-100 mb-4">Portfolio</h1>
      <div className="flex flex-col md:flex-row gap-6">
        <PaperPortfolio />
        <div className="hidden md:block w-px bg-bg-border" />
        <RealPortfolio />
      </div>
    </div>
  )
}
