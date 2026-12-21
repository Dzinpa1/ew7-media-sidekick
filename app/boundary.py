"""HTTP constraints for a single booth PC and explicitly paired LAN operators."""

import base64
import ipaddress
import secrets

from starlette.datastructures import MutableHeaders
from starlette.requests import Request
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse, PlainTextResponse

MAX_BODY = 26 * 1024 * 1024
LOCAL = {"127.0.0.1", "::1", "localhost"}
HEADERS = {
    "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}


class _BodyTooLargeError(HTTPException):
    """Raised internally when a streamed request body exceeds MAX_BODY."""


def is_local_request(req: Request) -> bool:
    """Return True when the HTTP request originates from loopback (or TestClient)."""
    host = req.headers.get("host", "").lower()
    peer = req.client.host if req.client else ""
    return peer in LOCAL or (peer == "testclient" and host == "testserver")


class BoothBoundary:
    def __init__(self, app, *, activity=None):
        self.app = app
        self.activity = activity

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        req = Request(scope)
        host = req.headers.get("host", "").lower()
        local = is_local_request(req)
        try:
            name = req.url.hostname
            if name not in LOCAL and not (local and name == "testserver"):
                ipaddress.ip_address(name)
        except ValueError:
            return await PlainTextResponse("Use the booth IP address.", 403)(scope, receive, send)
        origin = req.headers.get("origin")
        if (origin and origin.lower() != f"{req.url.scheme}://{host}") or req.headers.get(
            "sec-fetch-site"
        ) == "cross-site":
            return await PlainTextResponse("Open Sidekick directly.", 403)(scope, receive, send)
        if not local:
            pin = req.app.state.lan_password
            expected = b"Basic " + base64.b64encode(f"booth:{pin}".encode())
            if not pin or not secrets.compare_digest(req.headers.get("authorization", "").encode(), expected):
                return await PlainTextResponse(
                    "Pair with the booth PC.",
                    401,
                    headers={"WWW-Authenticate": 'Basic realm="Sidekick booth"'},
                )(scope, receive, send)
            if req.method != "GET" and req.url.path.rstrip("/").startswith("/api/settings"):
                return await PlainTextResponse("Use Settings on the booth PC.", 403)(scope, receive, send)

        bounded_receive = receive
        if req.method in {"POST", "PUT", "PATCH"}:
            length = req.headers.get("content-length")
            if length is not None:
                if not length.isdecimal() or len(length) > 10 or int(length) > MAX_BODY:
                    return await JSONResponse({"detail": "Provide a file under 25 MB."}, 413, headers=HEADERS)(scope, receive, send)

            received = 0

            async def _capped_receive():
                nonlocal received
                message = await receive()
                if message.get("type") == "http.request":
                    received += len(message.get("body", b""))
                    if received > MAX_BODY:
                        raise _BodyTooLargeError(413, "Provide a file under 25 MB.")
                return message

            bounded_receive = _capped_receive

        response_started = False

        async def send_headers(message):
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
                MutableHeaders(scope=message).update(HEADERS)
            await send(message)

        # The single ASGI event loop owns this counter. The tray only reads it.
        # Exclude long-lived progress streams, which can outlive the actual job.
        track = self.activity is not None and (
            req.method in {"POST", "PUT", "PATCH", "DELETE"} or req.url.path.endswith("/download")
        )
        if track:
            self.activity.active_transfers += 1
        try:
            await self.app(scope, bounded_receive, send_headers)
        except _BodyTooLargeError:
            if not response_started:
                await JSONResponse({"detail": "Provide a file under 25 MB."}, 413, headers=HEADERS)(scope, receive, send)
        finally:
            if track:
                self.activity.active_transfers -= 1
