import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { afterEach, expect, it, vi } from 'vitest'
import { ApiProvider } from '@/api/ApiProvider'
import type { ApiClient } from '@/api/client'
import { useMe } from '@/api/queries/auth'
import { useSaveFile } from '@/api/queries/useSaveFile'
import { saveFile } from '@/lib/download'

vi.mock('@/lib/download', () => ({ saveFile: vi.fn() }))
afterEach(() => vi.clearAllMocks())

const file = { blob: new Blob(['x']), filename: 'letter.docx' }

async function saver(appMode: 'web' | 'desktop', saveExport = vi.fn()) {
  const api = { getMe: async () => ({ appMode }), saveExport } as unknown as ApiClient
  const client = new QueryClient()
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={client}>
      <ApiProvider client={api}>{children}</ApiProvider>
    </QueryClientProvider>
  )
  const { result } = renderHook(() => ({ save: useSaveFile(), me: useMe() }), { wrapper })
  await waitFor(() => expect(result.current.me.data).toBeDefined())
  return result.current.save
}

it('downloads in the browser', async () => {
  const saveExport = vi.fn()
  expect(await (await saver('web', saveExport))(file)).toBe(true)
  expect(saveFile).toHaveBeenCalledWith(file)
  expect(saveExport).not.toHaveBeenCalled()
})

it('uses the Mac’s Save dialog in the desktop app, and knows when it was cancelled', async () => {
  const save = await saver('desktop', vi.fn().mockResolvedValueOnce(true).mockResolvedValue(false))
  expect(await save(file)).toBe(true)
  expect(await save(file)).toBe(false)
  expect(saveFile).not.toHaveBeenCalled()
})
