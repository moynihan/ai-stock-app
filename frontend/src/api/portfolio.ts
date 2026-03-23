import { api } from './client'

export interface RealHoldingInput {
  ticker: string
  amount_invested: number
  entry_price: number
  shares: number
  entry_date: string
  notes?: string
}

export const getPaper = () => api.get('/portfolio/paper').then(r => r.data)
export const getReal = () => api.get('/portfolio/real').then(r => r.data)
export const addReal = (data: RealHoldingInput) => api.post('/portfolio/real', data).then(r => r.data)
export const deleteReal = (id: string) => api.delete(`/portfolio/real/${id}`).then(r => r.data)
export const investInPick = (recommendationId: string) =>
  api.post(`/portfolio/paper/invest/${recommendationId}`).then(r => r.data)
