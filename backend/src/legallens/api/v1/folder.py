"""E · What only the desktop app can do: its document folder (DT-2, DEC-110), and saving an export with the Mac's own
dialog (DT-4.2). The page never names a path on the Mac."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, UploadFile

from legallens.api.deps import AppSettings, CurrentUser, WriteDB, load_matter
from legallens.api.v1.documents import accept_spooled
from legallens.config import Settings
from legallens.errors import ApiError
from legallens.schemas.common import problem_responses
from legallens.schemas.documents import DocumentFolderOut, ExportSaved, FolderFileIn, FolderFileOut, UploadAccepted
from legallens.services import dialogs as dialogs_svc
from legallens.services import documents as svc
from legallens.services import folder
from legallens.services.dialogs import Dialogs

router = APIRouter(tags=["E · Documents"])


def _desktop_only(settings: Settings) -> None:
    if settings.app_mode != "desktop":
        raise ApiError(403, "desktop_only", "Only the LegalLens desktop app can do this.")


def _dialogs(request: Request, settings: AppSettings) -> Dialogs:
    _desktop_only(settings)
    if request.app.state.dialogs is None:  # `legallens serve` in desktop mode
        raise ApiError(409, "no_window", "Open LegalLens in its own window to do this.")
    return request.app.state.dialogs  # type: ignore[no-any-return]


MacDialogs = Annotated[Dialogs, Depends(_dialogs)]


@router.get("/document-folder", operation_id="listDocumentFolder", responses=problem_responses(401, 403, 409))
def list_document_folder(me: CurrentUser, settings: AppSettings) -> DocumentFolderOut:
    _desktop_only(settings)
    return _listing(settings)


def _listing(settings: Settings) -> DocumentFolderOut:
    listing = folder.list_files(settings)
    return DocumentFolderOut(
        folder=str(settings.documents_path),
        files=[FolderFileOut(path=f.path, size_bytes=f.size, modified_at=f.modified_at) for f in listing.files],
        skipped=listing.skipped,
        truncated=listing.truncated,
    )


@router.post(
    "/document-folder/show",
    status_code=204,
    operation_id="showDocumentFolder",
    responses=problem_responses(401, 403, 409),
)
def show_document_folder(me: CurrentUser, settings: AppSettings) -> None:
    _desktop_only(settings)
    folder.show_in_finder(settings)


@router.post(
    "/document-folder/choose",
    operation_id="chooseDocumentFolder",
    responses=problem_responses(401, 403, 409, 422),
)
def choose_document_folder(me: CurrentUser, settings: AppSettings, dialogs: MacDialogs) -> DocumentFolderOut:
    """Opens the Mac's folder picker and waits. Cancelling keeps the folder, and answers with it."""
    folder.choose(settings, dialogs)
    return _listing(settings)


@router.post(
    "/exports/save",
    operation_id="saveExport",
    responses=problem_responses(401, 403, 409, 415),
)
def save_export(file: UploadFile, me: CurrentUser, dialogs: MacDialogs) -> ExportSaved:
    """Opens the Mac's Save dialog for an export the page has, and waits. The window can't download like a browser."""
    return ExportSaved(saved=dialogs_svc.save_export(dialogs, file.file, file.filename or ""))


@router.post(
    "/matters/{matter_id}/documents/from-folder",
    status_code=202,
    operation_id="addDocumentFromFolder",
    responses=problem_responses(401, 403, 404, 409, 413, 415, 422, 503),
)
def add_document_from_folder(
    matter_id: str, body: FolderFileIn, me: CurrentUser, db: WriteDB, settings: AppSettings
) -> UploadAccepted:
    """The file is copied first, then checked and scanned exactly like an upload. The original is never changed."""
    _desktop_only(settings)
    matter = load_matter(db, me, matter_id, writable=True)
    with folder.open_file(settings, body.path) as stream:
        spooled = svc.spool(stream, settings)
    return accept_spooled(db, settings, me, matter.id, spooled, body.path.rsplit("/", 1)[-1], body.origin)
