import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { getPaper, getReal, addReal, deleteReal } from '../api/portfolio'
import type { RealHoldingInput } from '../api/portfolio'
import { getLatest } from '../api/signals'
import type { Position, SellSignal } from '../types/portfolio'

export const usePaperPortfolio = () => useQuery<Position[]>({ queryKey: ['portfolio', 'paper'], queryFn: getPaper })
export const useRealPortfolio = () => useQuery<Position[]>({ queryKey: ['portfolio', 'real'], queryFn: getReal })
export const useSignals = () => useQuery<SellSignal[]>({ queryKey: ['signals'], queryFn: getLatest })

export function useAddReal() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: RealHoldingInput) => addReal(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['portfolio', 'real'] }),
  })
}
export function useDeleteReal() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => deleteReal(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['portfolio', 'real'] }),
  })
}
