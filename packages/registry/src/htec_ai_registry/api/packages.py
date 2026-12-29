"""Package routes of the API."""

from fastapi import APIRouter
from pydantic import BaseModel

from htec_ai_registry.dependencies import PageParam, PerPageParam, SessionDep
from htec_ai_registry.services import catalogue

router = APIRouter(prefix="/api/v1/packages", tags=["packages"])


class PackageList(BaseModel):
    """One page of packages. Installed CLIs read these fields, so don't rename or remove any."""

    items: list[catalogue.PackageSummary]
    total: int
    page: int
    per_page: int


@router.get("")
def list_packages(
    session: SessionDep,
    page: PageParam = catalogue.FIRST_PAGE,
    per_page: PerPageParam = catalogue.DEFAULT_PER_PAGE,
) -> PackageList:
    """List the packages that have a stable version, ordered by name."""
    result = catalogue.list_packages(session, page=page, per_page=per_page)
    return PackageList(items=result.items, total=result.total, page=page, per_page=per_page)
