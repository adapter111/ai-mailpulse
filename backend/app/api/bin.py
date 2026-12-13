from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status

from app.api.dependencies import CurrentUser, SessionDep
from app.schemas.bin import BinChange, BinChangeResult, BinItem, BinKind
from app.services import bin as bin_service

router = APIRouter(prefix="/bin", tags=["bin"])

RecordId = Annotated[int, Path(gt=0, le=2**31 - 1)]


@router.get("")
def list_items(session: SessionDep, user: CurrentUser) -> list[BinItem]:
    """Everything deleted in the last day, most recent first."""
    return bin_service.list_items(session, user)


@router.post("")
def change_many(body: BinChange, session: SessionDep, user: CurrentUser) -> BinChangeResult:
    """Delete or restore several records. Leaves out those that someone else already changed."""
    return BinChangeResult(changed=bin_service.change_many(session, user, body))


@router.post("/{kind}/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def move_to_bin(kind: BinKind, record_id: RecordId, session: SessionDep, user: CurrentUser) -> None:
    """Delete a record. It can be restored for one day."""
    if not bin_service.move_to_bin(session, user, kind, [record_id]):
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "This doesn't exist anymore. Reload the page."
        )


@router.post("/{kind}/{record_id}/restore", status_code=status.HTTP_204_NO_CONTENT)
def restore(kind: BinKind, record_id: RecordId, session: SessionDep, user: CurrentUser) -> None:
    """Take a record out of the bin again."""
    if not bin_service.restore(session, user, kind, [record_id]):
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "This isn't in the bin anymore. Reload the page."
        )


@router.delete("/{kind}/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_for_good(
    kind: BinKind, record_id: RecordId, session: SessionDep, user: CurrentUser
) -> None:
    """Delete a record that is in the bin. This can't be undone."""
    if not bin_service.delete_for_good(session, user, kind, [record_id]):
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "This isn't in the bin anymore. Reload the page."
        )
