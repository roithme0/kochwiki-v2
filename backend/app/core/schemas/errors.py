from http import HTTPStatus

from pydantic import BaseModel, ConfigDict


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    detail: str


NOT_FOUND_RESPONSE = {HTTPStatus.NOT_FOUND: {"model": ErrorResponse}}
CONFLICT_RESPONSE = {HTTPStatus.CONFLICT: {"model": ErrorResponse}}
NOT_FOUND_AND_CONFLICT_RESPONSES = {**NOT_FOUND_RESPONSE, **CONFLICT_RESPONSE}

AUTHENTICATION_RESPONSES = {
    HTTPStatus.UNAUTHORIZED: {
        "model": ErrorResponse,
        "description": "Invalid or expired session",
    },
    HTTPStatus.SERVICE_UNAVAILABLE: {
        "model": ErrorResponse,
        "description": "Login not configured",
    },
}

FORBIDDEN_RESPONSE = {
    HTTPStatus.FORBIDDEN: {
        "model": ErrorResponse,
        "description": "Untrusted request origin or insufficient permissions",
    }
}
