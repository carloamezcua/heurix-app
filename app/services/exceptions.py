"""Excepciones de la capa de servicios independientes del framework HTTP."""

from __future__ import annotations


class ServiceError(Exception):
    """Error de negocio/aplicación traducible a respuesta HTTP JSON."""

    status_code: int = 400

    def __init__(self, detail: str, status_code: int | None = None) -> None:
        super().__init__(detail)
        self.detail = detail
        if status_code is not None:
            self.status_code = status_code


class BadRequestError(ServiceError):
    status_code = 400


class NotFoundError(ServiceError):
    status_code = 404


class ConflictError(ServiceError):
    status_code = 409


class UnprocessableError(ServiceError):
    status_code = 422
