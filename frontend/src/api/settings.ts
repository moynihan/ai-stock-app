import { api } from './client'
export const getSettings = () => api.get('/settings').then(r => r.data)
export const updateSetting = (key: string, value: string) =>
  api.patch('/settings', { key, value }).then(r => r.data)
