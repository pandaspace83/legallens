import { FolderSearch } from 'lucide-react'
import { toast } from 'sonner'
import { useChooseDocumentFolder, useDocumentFolder } from '@/api/queries/documents'
import { Button } from '@/components/ui/Button'
import { ShowFolderButton } from '@/features/documents/ShowFolderButton'
import { errorText } from '@/lib/errors'

// Where the desktop app reads documents from, and the Mac's own picker to change it (DEC-114).
export function DocumentsFolder() {
  const { data, error } = useDocumentFolder()
  const choose = useChooseDocumentFolder()
  const change = () =>
    choose.mutate(undefined, {
      onSuccess: ({ folder }) => {
        if (folder !== data?.folder) toast.success('Documents folder changed')
      },
      onError: (e) => toast.error(errorText(e)),
    })

  return (
    <div>
      {error ? (
        <p role="alert" className="text-[14px] text-danger">
          {errorText(error)}
        </p>
      ) : (
        <p className="text-[14px] font-medium break-all text-fg">{data?.folder ?? 'Looking…'}</p>
      )}
      <p className="mt-1.5 max-w-[560px] text-[13px] text-fg-muted">
        Desktop, Documents and cloud folders can’t be used, because they can sync off this Mac.
        Changing the folder doesn’t affect documents already in a matter: LegalLens keeps its own
        copies.
      </p>
      <div className="mt-4 flex flex-wrap gap-2">
        <Button size="sm" variant="secondary" loading={choose.isPending} onClick={change}>
          <FolderSearch /> Choose another folder…
        </Button>
        {data ? <ShowFolderButton /> : null}
      </div>
    </div>
  )
}
