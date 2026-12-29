"""What routes can ask FastAPI for."""

from collections.abc import Callable, Iterator
from typing import Annotated

from fastapi import Depends, Query, Request
from pydantic import BeforeValidator
from sqlalchemy.orm import Session


def get_session(request: Request) -> Iterator[Session]:
    """Open a database session for one request, and close it afterwards."""
    with Session(request.app.state.engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def _empty_means(default: int) -> Callable[[object], object]:
    """Treat an empty value (`?page=`) as not given, which FastAPI would refuse."""
    return lambda value: default if value == "" else value


# The highest page prevents a database error from absurdly large numbers.
PageParam = Annotated[int, BeforeValidator(_empty_means(1)), Query(ge=1, le=10_000)]
PerPageParam = Annotated[int, BeforeValidator(_empty_means(20)), Query(ge=1, le=100)]
