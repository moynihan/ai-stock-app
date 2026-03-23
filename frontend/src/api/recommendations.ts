import { api } from './client'
export const getToday = () => api.get('/recommendations/today').then(r => r.data)
export const getByDate = (date: string) => api.get('/recommendations', { params: { date } }).then(r => r.data)
export const getByTicker = (ticker: string) => api.get(`/recommendations/ticker/${ticker}`).then(r => r.data)
export const triggerRun = (type: 'morning' | 'evening') => api.post('/recommendations/run', undefined, { params: { type } })
