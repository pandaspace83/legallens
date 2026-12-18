import { useMe } from '@/api/queries/auth'

/** True in the Mac app (DEC-108), where documents come from one folder and uploading is off (DEC-110). */
export function useDesktopMode() {
  return useMe().data?.appMode === 'desktop'
}
