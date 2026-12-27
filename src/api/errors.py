"""Bütün hataları {"code", "message"} biçiminde döndürür ve loglar."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from src.game.rules import RuleError

logger = logging.getLogger("waffle")


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def _response(request: Request, status: int, code: str, message: str) -> JSONResponse:
    logger.info("Reddedildi: %s %s -> %s %s", request.method, request.url.path, status, code)
    return JSONResponse({"code": code, "message": message}, status)


def register(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    def api_error(request: Request, error: ApiError) -> JSONResponse:
        return _response(request, error.status, error.code, error.message)

    @app.exception_handler(RuleError)
    def rule_error(request: Request, error: RuleError) -> JSONResponse:
        return _response(request, 422, error.code, error.message)

    @app.exception_handler(RequestValidationError)
    def invalid_request(request: Request, error: RequestValidationError) -> JSONResponse:
        fields = ", ".join(str(item["loc"][-1]) for item in error.errors())
        return _response(request, 422, "INVALID_REQUEST", f"Geçersiz alan: {fields}")

    @app.exception_handler(OperationalError)
    def database_error(request: Request, error: OperationalError) -> JSONResponse:
        logger.error("Veritabanı hatası: %s", request.url.path, exc_info=error)
        return JSONResponse(
            {"code": "DATABASE_UNAVAILABLE", "message": "Kafe şu an kapalı, tekrar deneyin."}, 503
        )

    @app.exception_handler(Exception)
    def unexpected_error(request: Request, error: Exception) -> JSONResponse:
        logger.error("Beklenmeyen hata: %s", request.url.path, exc_info=error)
        return JSONResponse(
            {"code": "INTERNAL_ERROR", "message": "Beklenmeyen bir hata oluştu."}, 500
        )
