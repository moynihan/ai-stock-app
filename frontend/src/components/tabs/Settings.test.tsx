import { render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Settings } from './Settings'

function Wrapper({ children }: { children: React.ReactNode }) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return <QueryClientProvider client={qc}>{children}</QueryClientProvider>
}

test('renders Settings tab with both setting rows', () => {
  render(<Wrapper><Settings /></Wrapper>)
  expect(screen.getByText('Settings')).toBeInTheDocument()
  expect(screen.getByText('Auto-invest in morning picks')).toBeInTheDocument()
  expect(screen.getByText('Paper investment amount')).toBeInTheDocument()
  expect(screen.getByText('Save')).toBeInTheDocument()
})
