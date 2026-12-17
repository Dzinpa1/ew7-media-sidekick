"""HTTP constraints for a single booth PC and explicitly paired LAN operators."""

import base64
import ipaddress
import secrets

from starlette.datastructures import MutableHeaders
from starlette.requests import Request
from starlette.responses import PlainTextResponse

MAX_BODY = 26 * 1024 * 1024
LOCAL = {"127.0.0.1", "::1", "localhost"}
HEADERS = {
    "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}


class BoothBoundary:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        req = Request(scope)
        host = req.headers.get("host", "").lower()
        peer = req.client.host if req.client else ""
        local = peer in LOCAL or (peer == "testclient" and host == "testserver")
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

        if req.method in {"POST", "PUT", "PATCH"}:
            length = req.headers.get("content-length", "")
            if not length.isdecimal() or len(length) > 10 or int(length) > MAX_BODY:
                return await PlainTextResponse("Provide a file under 25 MB.", 413)(scope, receive, send)

        async def send_headers(message):
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message).update(HEADERS)
            await send(message)

        await self.app(scope, receive, send_headers)
