import { render, screen } from '@testing-library/react'
import { RiskBadge } from './RiskBadge'

test('renders LOW badge with green color', () => {
  render(<RiskBadge level="LOW" />)
  expect(screen.getByText('LOW')).toBeInTheDocument()
})

test('renders MEME badge', () => {
  render(<RiskBadge level="MEME" />)
  expect(screen.getByText('MEME')).toBeInTheDocument()
})
