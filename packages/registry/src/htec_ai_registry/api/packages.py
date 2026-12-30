"""Package routes of the API."""

from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from htec_ai_registry.dependencies import (
    PageParam,
    PerPageParam,
    SearchParam,
    SessionDep,
    TagParam,
    TypeParam,
)
from htec_ai_registry.services import catalogue

router = APIRouter(prefix="/api/v1/packages", tags=["packages"])


class PackageList(BaseModel):
    """One page of packages. Installed CLIs read these fields, so don't rename or remove any."""

    items: list[catalogue.PackageSummary]
    total: int
    page: int
    per_page: int


class DependencyResponse(BaseModel):
    """A package that another one needs, and which versions of it work."""

    name: str
    range: str


class PackageResponse(BaseModel):
    """One package. Installed CLIs read these fields, so don't rename or remove any."""

    name: str
    type: str
    description: str
    tags: list[str]
    targets: list[str]
    latest_version: str
    published_at: datetime
    author: catalogue.Author
    dependencies: list[DependencyResponse]


@router.get("")
def list_packages(
    session: SessionDep,
    q: SearchParam = None,
    type: TypeParam = None,
    tag: TagParam = None,
    page: PageParam = catalogue.FIRST_PAGE,
    per_page: PerPageParam = catalogue.DEFAULT_PER_PAGE,
) -> PackageList:
    """List the packages with a stable version that match every given filter, ordered by name."""
    result = catalogue.list_packages(session, q=q, type=type, tag=tag, page=page, per_page=per_page)
    return PackageList(items=result.items, total=result.total, page=page, per_page=per_page)


# response_model sends only the fields listed there, so has_page stays out of the API.
@router.get("/{namespace}/{name}", response_model=PackageResponse)
def get_package(session: SessionDep, namespace: str, name: str) -> catalogue.PackageDetail:
    """Show the latest stable version of one package. The namespace includes its `@`."""
    package = catalogue.get_package(session, namespace=namespace, name=name)
    if package is None:
        raise HTTPException(404, "Package not found")
    return package
