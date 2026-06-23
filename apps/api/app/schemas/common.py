from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiMessage(BaseModel):
    message: str


class ErrorResponse(BaseModel):
    detail: str


class PaginatedResponse(BaseModel, Generic[T]):
    total: int
    limit: int
    offset: int
    items: list[T]

