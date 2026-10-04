"""Problem Details error responses."""

from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse


class AldenError(Exception):
    """Known application error that can be safely presented to a client."""

    def __init__(self, status_code: int, title: str, detail: str, error_type: str) -> None:
        self.status_code = status_code
        self.title = title
        self.detail = detail
        self.error_type = error_type
        super().__init__(detail)


def problem_response(
    request: Request,
    *,
    status_code: int,
    title: str,
    detail: str,
    error_type: str,
) -> JSONResponse:
    """Create the project-wide RFC 9457-compatible error envelope."""

    request_id = getattr(request.state, "request_id", None)
    body: dict[str, Any] = {
        "type": error_type,
        "title": title,
        "status": status_code,
        "detail": detail,
        "instance": str(request.url.path),
    }
    if request_id:
        body["request_id"] = request_id
    return JSONResponse(
        status_code=status_code, content=body, media_type="application/problem+json"
    )
