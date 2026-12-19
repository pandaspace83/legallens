import { useApi } from '@/api/ApiProvider'
import { useMe } from '@/api/queries/auth'
import type { ExportedFile } from '@/api/types'
import { saveFile } from '@/lib/download'

// Hands over a file the server made: a browser download or, in the desktop app, the Mac's Save dialog (DT-4.2).
// False when the lawyer pressed Cancel there, so that nothing on screen says the file was exported.
export function useSaveFile() {
  const api = useApi()
  const desktop = useMe().data?.appMode === 'desktop'
  return async (file: ExportedFile): Promise<boolean> => {
    if (desktop) return api.saveExport(file)
    saveFile(file)
    return true
  }
}
