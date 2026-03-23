import { render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { History } from './History'

function Wrapper({ children }: { children: React.ReactNode }) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return <QueryClientProvider client={qc}>{children}</QueryClientProvider>
}

test('renders History tab with browse by date mode by default', () => {
  render(<Wrapper><History /></Wrapper>)
  expect(screen.getByText('History')).toBeInTheDocument()
  expect(screen.getByText('Browse by Date')).toBeInTheDocument()
  expect(screen.getByText('Search by Ticker')).toBeInTheDocument()
})
