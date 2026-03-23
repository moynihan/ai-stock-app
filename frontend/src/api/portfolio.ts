import { api } from './client'
export const getPaper = () => api.get('/portfolio/paper').then(r => r.data)
export const getReal = () => api.get('/portfolio/real').then(r => r.data)
export const addReal = (data: object) => api.post('/portfolio/real', data).then(r => r.data)
export const deleteReal = (id: string) => api.delete(`/portfolio/real/${id}`)
export const investInPick = (recommendationId: string) =>
  api.post(`/portfolio/paper/invest/${recommendationId}`).then(r => r.data)
