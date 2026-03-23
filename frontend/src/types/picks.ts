export interface Pick {
  id: string
  ticker: string
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'MEME'
  reasoning: string
  gain_range_min: number
  gain_range_max: number
  confidence: number
  data_sources: Record<string, number>
  date?: string
}
