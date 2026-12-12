from pathlib import PureWindowsPath
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.api.dependencies import CurrentUser, SessionDep
from app.schemas.imports import ColumnMapping, ImportPreview, ImportRead
from app.services import imports
from app.services.csv_import import MAX_FILE_BYTES, CsvError

router = APIRouter(prefix="/imports", tags=["imports"])


def get_mapping(
    customer_message: Annotated[str | None, Form()] = None,
    external_id: Annotated[str | None, Form()] = None,
    submitted_at: Annotated[str | None, Form()] = None,
) -> ColumnMapping:
    return ColumnMapping(
        customer_message=customer_message or None,
        external_id=external_id or None,
        submitted_at=submitted_at or None,
    )


CsvFile = Annotated[UploadFile, File(description="A UTF-8 CSV file with column names")]
MappingDep = Annotated[ColumnMapping, Depends(get_mapping)]


def _read(file: UploadFile) -> tuple[str, bytes]:
    # PureWindowsPath splits on both / and \, so only the file name is kept.
    name = PureWindowsPath(file.filename or "").name.replace("\0", "")
    # One byte over the limit is enough to know the file is too large.
    return name[-255:] or "upload.csv", file.file.read(MAX_FILE_BYTES + 1)


def _unusable(error: CsvError) -> HTTPException:
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error))


@router.post("/preview")
def preview_import(
    file: CsvFile, mapping: MappingDep, session: SessionDep, user: CurrentUser
) -> ImportPreview:
    """Check a file without saving anything. Without a message column, a mapping is suggested."""
    filename, content = _read(file)
    chosen = mapping if mapping.customer_message else None
    try:
        return imports.preview_import(session, user, filename, content, chosen)
    except CsvError as error:
        raise _unusable(error) from error


@router.post("", status_code=status.HTTP_201_CREATED)
def create_import(
    file: CsvFile, mapping: MappingDep, session: SessionDep, user: CurrentUser
) -> ImportRead:
    filename, content = _read(file)
    try:
        return imports.create_import(session, user, filename, content, mapping)
    except CsvError as error:
        raise _unusable(error) from error


@router.get("")
def list_imports(session: SessionDep, user: CurrentUser) -> list[ImportRead]:
    """The latest imports, newest first."""
    return imports.list_imports(session, user)
