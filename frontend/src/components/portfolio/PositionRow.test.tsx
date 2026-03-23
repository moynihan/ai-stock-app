import { render, screen } from '@testing-library/react'
import { PositionRow } from './PositionRow'

const position = {
  id: '1',
  ticker: 'AAPL',
  entry_price: 150.00,
  current_price: 165.00,
  gain_loss_dollars: 15.00,
  gain_loss_pct: 10.0,
  shares: 10,
}

test('renders ticker and prices', () => {
  render(<PositionRow position={position} />)
  expect(screen.getByText('AAPL')).toBeInTheDocument()
  expect(screen.getByText('$150.00')).toBeInTheDocument()
  expect(screen.getByText('$165.00')).toBeInTheDocument()
})

test('shows signal badge when signal is provided', () => {
  render(<PositionRow position={position} signal={{ signal: 'HOLD', position_id: '1' }} />)
  expect(screen.getByText('HOLD')).toBeInTheDocument()
})
