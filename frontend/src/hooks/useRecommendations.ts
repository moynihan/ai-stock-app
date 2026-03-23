import { useQuery } from '@tanstack/react-query'
import type { Pick } from '../types/picks'
import { getToday, getByDate, getByTicker } from '../api/recommendations'

export const useToday = () => useQuery<Pick[]>({ queryKey: ['recommendations', 'today'], queryFn: getToday })
export const useByDate = (date: string) =>
  useQuery({ queryKey: ['recommendations', date], queryFn: () => getByDate(date), enabled: !!date })
export const useByTicker = (ticker: string) =>
  useQuery({ queryKey: ['recommendations', 'ticker', ticker], queryFn: () => getByTicker(ticker), enabled: !!ticker })
