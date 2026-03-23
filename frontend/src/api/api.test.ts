import { describe, it, expect, vi, beforeEach } from 'vitest'
import { api } from './client'

vi.mock('./client', () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
  },
}))

const mockApi = api as unknown as { get: ReturnType<typeof vi.fn>; post: ReturnType<typeof vi.fn>; patch: ReturnType<typeof vi.fn>; delete: ReturnType<typeof vi.fn> }

beforeEach(() => {
  vi.clearAllMocks()
  vi.resetModules()
})

describe('recommendations API', () => {
  it('getToday calls correct endpoint', async () => {
    mockApi.get.mockResolvedValue({ data: [] })
    const { getToday } = await import('./recommendations')
    await getToday()
    expect(mockApi.get).toHaveBeenCalledWith('/recommendations/today')
  })
})

describe('portfolio API', () => {
  it('getPaper calls correct endpoint', async () => {
    mockApi.get.mockResolvedValue({ data: [] })
    const { getPaper } = await import('./portfolio')
    await getPaper()
    expect(mockApi.get).toHaveBeenCalledWith('/portfolio/paper')
  })
})

describe('settings API', () => {
  it('getSettings calls correct endpoint', async () => {
    mockApi.get.mockResolvedValue({ data: {} })
    const { getSettings } = await import('./settings')
    await getSettings()
    expect(mockApi.get).toHaveBeenCalledWith('/settings')
  })
})
