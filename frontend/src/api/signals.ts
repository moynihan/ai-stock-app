import { api } from './client'
export const getLatest = () => api.get('/signals/latest').then(r => r.data)
