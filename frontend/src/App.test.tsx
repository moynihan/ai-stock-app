import { render, screen } from '@testing-library/react'
import App from './App'

test('renders without crashing', () => {
  render(<App />)
  // Just ensure it renders without throwing
  expect(document.body).toBeInTheDocument()
})
