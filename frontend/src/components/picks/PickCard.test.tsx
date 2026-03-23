import { render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { PickCard } from './PickCard'

const pick = {
  id: '123',
  ticker: 'NVDA',
  risk_level: 'HIGH' as const,
  reasoning: 'Strong momentum.',
  gain_range_min: 10,
  gain_range_max: 20,
  confidence: 8,
  data_sources: { reddit: 0.6, news: 0.4 },
}

function Wrapper({ children }: { children: React.ReactNode }) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return <QueryClientProvider client={qc}>{children}</QueryClientProvider>
}

test('renders ticker and risk level', () => {
  render(<Wrapper><PickCard pick={pick} /></Wrapper>)
  expect(screen.getByText('NVDA')).toBeInTheDocument()
  expect(screen.getByText('HIGH')).toBeInTheDocument()
})

test('renders confidence and reasoning', () => {
  render(<Wrapper><PickCard pick={pick} /></Wrapper>)
  expect(screen.getByText('Confidence: 8/10')).toBeInTheDocument()
  expect(screen.getByText('Strong momentum.')).toBeInTheDocument()
})
