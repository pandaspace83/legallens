import { FolderOpen } from 'lucide-react'
import { toast } from 'sonner'
import { useShowDocumentFolder } from '@/api/queries/documents'
import { Button } from '@/components/ui/Button'
import { errorText } from '@/lib/errors'

// Opens the LegalLens folder in Finder, so the lawyer can add files or find an original (DEC-110).
export function ShowFolderButton({ className }: { className?: string }) {
  const show = useShowDocumentFolder()
  return (
    <Button
      size="sm"
      variant="secondary"
      className={className}
      loading={show.isPending}
      onClick={() => show.mutate(undefined, { onError: (error) => toast.error(errorText(error)) })}
    >
      <FolderOpen /> Show folder in Finder
    </Button>
  )
}
