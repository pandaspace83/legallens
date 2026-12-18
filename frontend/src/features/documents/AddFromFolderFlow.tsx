import { AlertCircle, FolderOpen, Info, Loader2, Lock, RefreshCw, ShieldAlert } from 'lucide-react'
import { useState } from 'react'
import { useParams } from 'react-router'
import { useAddFromFolder, useDocumentFolder, useDocuments } from '@/api/queries/documents'
import type { DocumentFolder, DocumentOrigin, ID } from '@/api/types'
import { DocumentIcon } from '@/components/common/DocumentIcon'
import { EmptyState } from '@/components/common/EmptyState'
import { LoadError } from '@/components/common/LoadError'
import { Button } from '@/components/ui/Button'
import { Checkbox } from '@/components/ui/Checkbox'
import { DialogBody, DialogContent, DialogFooter } from '@/components/ui/Dialog'
import { Segmented } from '@/components/ui/Segmented'
import { Skeleton } from '@/components/ui/Skeleton'
import { IngestionProgress } from '@/features/documents/IngestionProgress'
import { ORIGINS } from '@/features/documents/origins'
import { ShowFolderButton } from '@/features/documents/ShowFolderButton'
import { useSystemStatus } from '@/features/shell/useSystemStatus'
import { useViewer } from '@/features/viewer/useViewer'
import { errorText } from '@/lib/errors'
import { formatBytes, plural } from '@/lib/format'

// The desktop app's version of the upload dialog (DEC-110, DEC-114): choose files from the LegalLens folder, tag who
// each came from, then watch them process. Nothing is added just by being in the folder.
type FolderFile = DocumentFolder['files'][number]

interface Added {
  path: string
  documentId?: ID
  error?: string
}

const nameOf = (path: string) => path.split('/').at(-1) ?? path
const kindOf = (path: string) => {
  const extension = path.toLowerCase().split('.').pop()
  return extension === 'docx' || extension === 'eml' || extension === 'msg' || extension === 'txt'
    ? extension
    : 'pdf'
}

export function AddFromFolderFlow({
  droppedFiles,
  onClose,
}: {
  /** Files were dropped on the page. They can't be added that way, so the dialog says what to do. */
  droppedFiles: boolean
  onClose: () => void
}) {
  const { matterId = '' } = useParams()
  const { data: documents = [] } = useDocuments(matterId)
  const folder = useDocumentFolder()
  const add = useAddFromFolder(matterId)
  const { scannerDown } = useSystemStatus()
  const { open: openDocument } = useViewer()
  // Which files are ticked, and who each came from once said.
  const [chosen, setChosen] = useState<Map<string, DocumentOrigin | undefined>>(new Map())
  const [added, setAdded] = useState<Added[]>([])
  const [phase, setPhase] = useState<'select' | 'adding' | 'progress'>('select')

  const files = folder.data?.files ?? []
  // A file that has since left the folder is no longer chosen.
  const picked = files.filter((f) => chosen.has(f.path))
  const untagged = picked.filter((f) => !chosen.get(f.path))
  const inMatter = new Set(documents.map((d) => d.name))

  const choose = (path: string, on: boolean) =>
    setChosen((current) => {
      const next = new Map(current)
      if (on) next.set(path, current.get(path))
      else next.delete(path)
      return next
    })
  const setOrigin = (path: string, origin: DocumentOrigin) =>
    setChosen((current) => new Map(current).set(path, origin))

  const start = async () => {
    setPhase('adding')
    setAdded(picked.map((f) => ({ path: f.path })))
    for (const file of picked) {
      const origin = chosen.get(file.path)
      if (!origin) continue
      const update = (patch: Partial<Added>) =>
        setAdded((all) => all.map((a) => (a.path === file.path ? { ...a, ...patch } : a)))
      try {
        const { document } = await add.mutateAsync({ path: file.path, origin })
        update({ documentId: document.id })
      } catch (error) {
        update({ error: errorText(error) })
      }
    }
    setPhase('progress')
  }

  const live = added
    .map((a) => documents.find((d) => d.id === a.documentId))
    .filter((d) => d !== undefined)
  const allDone =
    phase === 'progress' &&
    live.every((d) => d.status === 'ready' || d.status === 'failed' || d.status === 'quarantined')

  const row = (file: FolderFile) => {
    const on = chosen.has(file.path)
    return (
      <li key={file.path} className="flex items-center gap-3 px-3.5 py-3">
        <Checkbox
          checked={on}
          onCheckedChange={(v) => choose(file.path, v)}
          label={`Add ${file.path}`}
        />
        <DocumentIcon kind={kindOf(file.path)} className="size-[18px] shrink-0 text-fg-subtle" />
        <div className="min-w-0 flex-1">
          <p className="truncate text-[13.5px] font-medium text-fg">{file.path}</p>
          <p className="mt-0.5 text-[12.5px] text-fg-subtle">
            {formatBytes(file.sizeBytes)} · changed{' '}
            {new Date(file.modifiedAt).toLocaleDateString('en-US', { dateStyle: 'medium' })}
            {inMatter.has(nameOf(file.path)) ? ' · a file with this name is in this matter' : ''}
          </p>
        </div>
        {on ? (
          <Segmented
            label={`${file.path} is from`}
            value={chosen.get(file.path)}
            onChange={(origin) => setOrigin(file.path, origin)}
            options={ORIGINS}
            invalid={!chosen.get(file.path)}
          />
        ) : null}
      </li>
    )
  }

  return (
    <DialogContent
      size="lg"
      title={
        phase === 'select'
          ? 'Add from your folder'
          : allDone
            ? 'Documents processed'
            : 'Processing documents'
      }
      description={
        phase === 'select'
          ? 'Choose files from your LegalLens folder. Tag each one with who it came from.'
          : allDone
            ? 'Everything below has been processed. You can close this window.'
            : 'You can close this window; processing continues and you’ll be notified when each file is ready.'
      }
    >
      <DialogBody>
        {phase === 'select' ? (
          <>
            {scannerDown ? (
              <p
                role="alert"
                className="mb-4 flex items-start gap-2.5 rounded-control border border-warning/25 bg-warning-tint px-3.5 py-3 text-[13px] text-warning"
              >
                <ShieldAlert className="mt-0.5 size-4 shrink-0" aria-hidden />
                The malware scanner isn’t responding, so files can’t be checked. Adding files is
                paused until it’s back; nothing is stored unchecked.
              </p>
            ) : null}
            {droppedFiles ? (
              <p
                role="status"
                className="mb-4 flex items-start gap-2.5 rounded-control border border-line bg-app px-3.5 py-3 text-[13px] text-fg-muted"
              >
                <Info className="mt-0.5 size-4 shrink-0" aria-hidden />
                Dropped files aren’t added. Put them in your LegalLens folder, then press Refresh.
              </p>
            ) : null}
            {folder.isPending ? (
              <div className="space-y-2">
                <Skeleton className="h-10" />
                <Skeleton className="h-10" />
              </div>
            ) : folder.isError ? (
              <LoadError
                what="Your LegalLens folder"
                onRetry={() => void folder.refetch()}
                retrying={folder.isFetching}
              />
            ) : (
              <>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="min-w-0 text-[12.5px] break-all text-fg-subtle">
                    {folder.data.folder}
                  </p>
                  <div className="flex shrink-0 gap-2">
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => void folder.refetch()}
                      loading={folder.isFetching}
                    >
                      <RefreshCw /> Refresh
                    </Button>
                    <ShowFolderButton />
                  </div>
                </div>
                {files.length ? (
                  <>
                    {picked.length > 1 ? (
                      <div className="mt-3 flex items-center justify-end gap-2 text-[12.5px] text-fg-muted">
                        Mark all as
                        <Segmented
                          size="sm"
                          label="Mark all files as from"
                          value={
                            picked.every((f) => chosen.get(f.path) === chosen.get(picked[0]!.path))
                              ? chosen.get(picked[0]!.path)
                              : undefined
                          }
                          onChange={(origin) =>
                            setChosen(new Map(picked.map((f) => [f.path, origin])))
                          }
                          options={ORIGINS}
                        />
                      </div>
                    ) : null}
                    <ul className="mt-3 divide-y divide-line rounded-card border border-line">
                      {files.map(row)}
                    </ul>
                  </>
                ) : (
                  <EmptyState
                    icon={FolderOpen}
                    title="No files to add"
                    description="Put PDF, DOCX, EML, MSG or TXT files in this folder, then press Refresh."
                  />
                )}
                {folder.data.skipped ? (
                  <p className="mt-3 text-[12.5px] text-fg-subtle">
                    {plural(folder.data.skipped, 'item')} not shown: other file types, shortcuts or
                    links, and folders LegalLens can’t open.
                  </p>
                ) : null}
                {folder.data.truncated ? (
                  <p className="mt-2 text-[12.5px] text-fg-subtle">
                    This folder holds more files than one list shows. Move older ones elsewhere to
                    see the rest.
                  </p>
                ) : null}
              </>
            )}
          </>
        ) : (
          <ul className="divide-y divide-line">
            {added.map((item) => {
              const doc = documents.find((d) => d.id === item.documentId)
              if (doc) {
                return (
                  <li key={item.path}>
                    <IngestionProgress
                      document={doc}
                      onOpen={() => {
                        onClose()
                        openDocument(doc.id)
                      }}
                    />
                  </li>
                )
              }
              if (item.error) {
                return (
                  <li key={item.path} className="flex gap-3 py-3 text-[13px]">
                    <AlertCircle className="mt-0.5 size-4 shrink-0 text-danger" aria-hidden />
                    <span className="min-w-0">
                      <span className="block truncate font-medium text-fg">{item.path}</span>
                      <span className="text-danger">Not added. {item.error}</span>
                    </span>
                  </li>
                )
              }
              return (
                <li
                  key={item.path}
                  className="flex items-center gap-2 py-3 text-[13px] text-fg-muted"
                >
                  <Loader2 className="size-3.5 animate-spin" aria-hidden /> Adding {item.path}…
                </li>
              )
            })}
          </ul>
        )}
      </DialogBody>

      <DialogFooter className="justify-between">
        <p className="flex items-center gap-1.5 text-[12.5px] text-fg-subtle">
          <Lock className="size-3.5" aria-hidden /> Files stay on this computer
        </p>
        {phase === 'select' ? (
          <div className="flex items-center gap-2">
            <Button variant="ghost" onClick={onClose}>
              Cancel
            </Button>
            <Button
              variant="primary"
              disabled={!picked.length || untagged.length > 0 || scannerDown}
              onClick={() => void start()}
            >
              {untagged.length
                ? `Tag ${plural(untagged.length, 'file')} to continue`
                : `Add ${picked.length ? plural(picked.length, 'file') : ''}`.trim()}
            </Button>
          </div>
        ) : (
          <Button
            variant={allDone ? 'primary' : 'secondary'}
            onClick={onClose}
            loading={phase === 'adding'}
          >
            {allDone ? 'Done' : 'Keep working'}
          </Button>
        )}
      </DialogFooter>
    </DialogContent>
  )
}
