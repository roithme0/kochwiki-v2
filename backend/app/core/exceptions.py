from http import HTTPStatus


class DomainError(Exception):
    status_code: int

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class NotFoundError(DomainError):
    status_code = HTTPStatus.NOT_FOUND


class ConflictError(DomainError):
    status_code = HTTPStatus.CONFLICT


class ForbiddenError(DomainError):
    status_code = HTTPStatus.FORBIDDEN
