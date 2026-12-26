from __future__ import annotations

from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from .config import settings

RequestHandler = Callable[[Request], Awaitable[Response]]


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestHandler) -> Response:
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                parsed_length = int(content_length)
                if parsed_length < 0:
                    return self._error(request, 400, "bad_request", "Invalid Content-Length.")
                body_limit = (
                    settings.max_plugin_request_bytes
                    if request.url.path.startswith("/api/plugins")
                    else settings.max_request_body_bytes
                )
                if parsed_length > body_limit:
                    return self._error(
                        request,
                        413,
                        "payload_too_large",
                        "Request body is too large.",
                    )
            except ValueError:
                return self._error(request, 400, "bad_request", "Invalid Content-Length.")

        response = await call_next(request)
        self._apply_headers(request, response)
        return response

    @classmethod
    def _error(
        cls,
        request: Request,
        status_code: int,
        code: str,
        message: str,
    ) -> JSONResponse:
        response = JSONResponse(
            status_code=status_code,
            content={"error": {"code": code, "message": message}},
        )
        cls._apply_headers(request, response)
        return response

    @staticmethod
    def _apply_headers(request: Request, response: Response) -> None:
        headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
            "Permissions-Policy": "camera=(self), microphone=(), geolocation=()",
            "Cross-Origin-Opener-Policy": "same-origin",
            "Cross-Origin-Resource-Policy": "same-origin",
            "X-Permitted-Cross-Domain-Policies": "none",
        }
        if settings.secure_cookies:
            headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

        path = request.url.path
        # The interactive docs load Swagger UI assets and inline bootstrap code.
        # A strict CSP would break them, so apply it to data endpoints only.
        if path.startswith(("/api", "/v1", "/device")) and not path.startswith(
            ("/api/docs", "/api/openapi.json")
        ):
            headers["Content-Security-Policy"] = (
                "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
            )

        for key, value in headers.items():
            response.headers.setdefault(key, value)

        if path.startswith(("/api", "/v1", "/device")):
            response.headers.setdefault("Cache-Control", "no-store")
            response.headers.setdefault("Pragma", "no-cache")
