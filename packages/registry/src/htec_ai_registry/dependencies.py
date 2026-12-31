"""What routes can ask FastAPI for."""

from collections.abc import Callable, Iterator
from typing import Annotated

from fastapi import Depends, Query, Request
from pydantic import AfterValidator, BeforeValidator, Field
from sqlalchemy.orm import Session

from htec_ai_manifest import PackageType
from htec_ai_registry.services.catalogue import DEFAULT_PER_PAGE, FIRST_PAGE
from htec_ai_registry.storage import Storage


def get_session(request: Request) -> Iterator[Session]:
    """Open a database session for one request, and close it afterwards."""
    with Session(request.app.state.engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def get_storage(request: Request) -> Storage:
    """Give the storage that holds the package archives."""
    storage: Storage = request.app.state.storage
    return storage


StorageDep = Annotated[Storage, Depends(get_storage)]


def _empty_means(default: int | None) -> Callable[[object], object]:
    """Treat an empty value (`?page=`) as not given, which FastAPI would refuse."""
    return lambda value: default if value == "" else value


def _check_no_null(value: str) -> str:
    if "\0" in value:  # PostgreSQL refuses it, which would be a server error
        raise ValueError("must not contain a null character")
    return value


# The highest page prevents a database error from absurdly large numbers.
PageParam = Annotated[int, BeforeValidator(_empty_means(FIRST_PAGE)), Query(ge=1, le=10_000)]
PerPageParam = Annotated[int, BeforeValidator(_empty_means(DEFAULT_PER_PAGE)), Query(ge=1, le=100)]

# These rules are for the text itself. On `str | None` they would fail for an empty value.
_PlainText = Annotated[str, AfterValidator(_check_no_null)]
_SearchText = Annotated[_PlainText, Field(max_length=100)]

SearchParam = Annotated[_SearchText | None, BeforeValidator(_empty_means(None)), Query()]
TypeParam = Annotated[PackageType | None, BeforeValidator(_empty_means(None)), Query()]
TagParam = Annotated[_PlainText | None, BeforeValidator(_empty_means(None)), Query()]
