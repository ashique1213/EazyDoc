import logging
import re
import time
import uuid
from typing import Callable
from django.http import HttpRequest, HttpResponse
from config.logging import set_current_request_id, clear_current_request_id

# Regex to validate incoming X-Request-ID or X-Correlation-ID headers:
# Must be alphanumeric, dashes, or underscores, between 8 and 64 characters long.
# Prevents arbitrary, oversized, or malicious content (e.g. CRLF injection, control characters).
VALID_REQUEST_ID_REGEX = re.compile(r"^[a-zA-Z0-9_\-]{8,64}$")
request_logger = logging.getLogger("apps.requests")


class RequestIDMiddleware:
    """
    Middleware that establishes and propagates end-to-end Request & Correlation IDs
    and emits structured request/response completion logs.
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        incoming_id = (
            request.META.get("HTTP_X_REQUEST_ID")
            or request.META.get("HTTP_X_CORRELATION_ID")
            or ""
        ).strip()

        if incoming_id and VALID_REQUEST_ID_REGEX.match(incoming_id):
            request_id = incoming_id
        else:
            request_id = f"req_{uuid.uuid4().hex}"

        request.request_id = request_id
        set_current_request_id(request_id)
        started_at = time.perf_counter()

        try:
            response = self.get_response(request)
            response["X-Request-ID"] = request_id
            duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
            user_obj = getattr(request, "user", None)
            user_id = str(user_obj.id) if (user_obj and getattr(user_obj, "is_authenticated", False)) else "anon"
            raw_status = getattr(response, "status_code", 200)
            status_code = raw_status if isinstance(raw_status, int) else 200

            log_extra = {
                "request_id": request_id,
                "method": request.method,
                "path": request.path,
                "status_code": status_code,
                "duration_ms": duration_ms,
                "user_id": user_id,
            }
            if status_code >= 500:
                request_logger.error(
                    "%s %s -> %s (%.2fms) user=%s",
                    request.method,
                    request.path,
                    status_code,
                    duration_ms,
                    user_id,
                    extra=log_extra,
                )
            elif status_code >= 400:
                request_logger.warning(
                    "%s %s -> %s (%.2fms) user=%s",
                    request.method,
                    request.path,
                    status_code,
                    duration_ms,
                    user_id,
                    extra=log_extra,
                )
            else:
                request_logger.info(
                    "%s %s -> %s (%.2fms) user=%s",
                    request.method,
                    request.path,
                    status_code,
                    duration_ms,
                    user_id,
                    extra=log_extra,
                )
            return response
        finally:
            clear_current_request_id()
