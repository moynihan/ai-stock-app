export interface Position {
  id: string
  ticker: string
  entry_price: number
  current_price: number
  gain_loss_dollars: number
  gain_loss_pct: number
  shares: number
}

export interface SellSignal {
  signal: string
  position_id: string
}
