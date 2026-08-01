"""Cross-cutting middleware.

CorrelationIdMiddleware attaches a stable request id to every request so logs and
background jobs spawned from a request can be traced end to end. The tenant-resolution
middleware lands in Phase 1.
"""
import uuid

CORRELATION_HEADER = "HTTP_X_REQUEST_ID"
RESPONSE_HEADER = "X-Request-ID"


class CorrelationIdMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = request.META.get(CORRELATION_HEADER) or uuid.uuid4().hex
        request.request_id = request_id
        response = self.get_response(request)
        response[RESPONSE_HEADER] = request_id
        return response


class SecurityHeadersMiddleware:
    """Attach baseline security response headers, including a strict CSP.

    The API returns JSON and the SPA is served separately, so a restrictive default
    policy is safe here. Adjust ``CSP_POLICY`` if the backend ever serves HTML apps.
    """

    CSP_POLICY = (
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; "
        "form-action 'self'"
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        # Strict policy for the JSON API; leave admin/static (server-rendered HTML)
        # to Django's own defaults so their assets still load.
        if request.path.startswith("/api/"):
            response.setdefault("Content-Security-Policy", self.CSP_POLICY)
        response.setdefault("X-Content-Type-Options", "nosniff")
        response.setdefault("Referrer-Policy", "no-referrer")
        response.setdefault("X-Frame-Options", "DENY")
        return response
