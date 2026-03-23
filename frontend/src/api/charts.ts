import { api } from './client'
export const getChart = (ticker: string, period = '3mo') =>
  api.get(`/chart/${ticker}`, { params: { period } }).then(r => r.data)
export const simulate = (ticker: string, months: number, amount: number) =>
  api.get(`/simulate/${ticker}`, { params: { months, amount } }).then(r => r.data)
