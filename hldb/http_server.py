"""Однопоточный на принимаемые соединения HTTP-сервер HLDB.

Отдаёт статику из public/ и обрабатывает /api/* без nginx и других прокси.
"""

from __future__ import annotations

import json
import logging
import mimetypes
import posixpath
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Optional
from urllib.parse import parse_qs, unquote, urlparse

from .api import Api, ApiError
from .config import Settings
from .i18n import language_from_header, set_request_language, tr

SERVICE_INDEX_RE = re.compile(r"^/api/services/(\d+)$")

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".ico": "image/x-icon",
    ".txt": "text/plain; charset=utf-8",
    ".woff2": "font/woff2",
}


def content_type(path: Path) -> str:
    return CONTENT_TYPES.get(path.suffix.lower(), mimetypes.guess_type(str(path))[0] or "application/octet-stream")


def make_handler(settings: Settings, api: Optional[Api] = None) -> type[BaseHTTPRequestHandler]:
    application = api or Api(settings)
    public_root = settings.public_dir.resolve()

    class HldbHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "HLDB"
        sys_version = ""

        def do_GET(self) -> None:
            self._handle(False)

        def do_HEAD(self) -> None:
            self._handle(True)

        def do_POST(self) -> None:
            self._handle(False)

        def do_PUT(self) -> None:
            self._handle(False)

        def do_DELETE(self) -> None:
            self._handle(False)

        def do_OPTIONS(self) -> None:
            self._send_bytes(204, b"", "text/plain", head_only=False, extra_headers={
                "Allow": "GET, HEAD, POST, PUT, DELETE, OPTIONS",
                "Cache-Control": "no-store",
            })

        def _handle(self, head_only: bool) -> None:
            set_request_language(
                language_from_header(self.headers.get("Accept-Language", ""))
            )
            parsed = urlparse(self.path)
            path = unquote(parsed.path)

            try:
                if path.startswith("/api/"):
                    self._handle_api(path, parsed.query, head_only)
                elif path == "/api":
                    self._json(404, {"error": tr("errors.not_found")}, head_only)
                else:
                    self._serve_static(path, head_only)
            except ApiError as error:
                self._json(error.status, {"error": error.message}, head_only)
            except (BrokenPipeError, ConnectionResetError):
                self.close_connection = True
            except Exception:
                logging.exception("Необработанная ошибка запроса %s", self.path)
                try:
                    self._json(500, {"error": tr("errors.internal")}, head_only)
                except (BrokenPipeError, ConnectionResetError):
                    self.close_connection = True

        def _handle_api(self, path: str, query: str, head_only: bool) -> None:
            method = "GET" if self.command in ("GET", "HEAD") else self.command

            if method == "GET":
                if path == "/api/health":
                    return self._json(200, application.health(), head_only)
                if path == "/api/ping":
                    host = parse_qs(query).get("host", [""])[0]
                    return self._json(200, application.ping(host), head_only)
                if path == "/api/icons":
                    return self._json(200, application.icons_list(), head_only)
                if path == "/api/backgrounds":
                    return self._json(200, application.backgrounds(), head_only)
                if path == "/api/theme-template":
                    return self._json(200, application.theme_template(), head_only)
                if path == "/api/settings":
                    return self._json(200, application.get_app_settings(), head_only)
                if path == "/api/services":
                    return self._json(200, application.services(), head_only)

            if method == "POST" and path == "/api/services":
                status, payload = application.add_service(self._read_json())
                return self._json(status, payload, head_only)

            if method == "POST" and path == "/api/settings":
                status, payload = application.save_app_settings(self._read_json())
                return self._json(status, payload, head_only)

            if method == "POST" and path == "/api/settings/reset":
                return self._json(200, application.reset_app_settings(), head_only)

            if method == "POST" and path == "/api/backgrounds":
                data = self._read_raw(
                    settings.max_background_size,
                    "errors.background_too_large",
                )
                status, payload = application.upload_background(
                    data, self.headers.get("Content-Type", "")
                )
                return self._json(status, payload, head_only)

            if method == "PUT":
                match = SERVICE_INDEX_RE.fullmatch(path)
                if match:
                    status, payload = application.update_service(
                        int(match.group(1)), self._read_json()
                    )
                    return self._json(status, payload, head_only)

            if method == "DELETE":
                match = SERVICE_INDEX_RE.fullmatch(path)
                if match:
                    status, payload = application.delete_service(int(match.group(1)))
                    return self._json(status, payload, head_only)

            self._json(404, {"error": tr("errors.route_not_found")}, head_only)

        def _read_json(self) -> Any:
            try:
                length = int(self.headers.get("Content-Length", 0))
            except (TypeError, ValueError) as error:
                raise ApiError(400, tr("errors.content_length")) from error

            if length <= 0:
                raise ApiError(400, tr("errors.empty_body"))
            if length > settings.max_body_size:
                raise ApiError(413, tr("errors.body_too_large"))

            try:
                return json.loads(self.rfile.read(length).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise ApiError(400, tr("errors.invalid_json")) from error

        def _read_raw(self, max_size: int, too_large_key: str) -> bytes:
            try:
                length = int(self.headers.get("Content-Length", 0))
            except (TypeError, ValueError) as error:
                raise ApiError(400, tr("errors.content_length")) from error

            if length <= 0:
                raise ApiError(400, tr("errors.empty_body"))
            if length > max_size:
                # Тело не читаем: соединение нужно закрыть, иначе следующий
                # запрос в keep-alive будет разобран неправильно.
                self.close_connection = True
                raise ApiError(413, tr(too_large_key))

            data = self.rfile.read(length)
            if len(data) != length:
                raise ApiError(400, tr("errors.incomplete_body"))
            return data

        def _json(self, status: int, payload: Any, head_only: bool = False) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self._send_bytes(
                status,
                body,
                "application/json; charset=utf-8",
                head_only=head_only,
                extra_headers={"Cache-Control": "no-store"},
            )

        def _serve_static(self, path: str, head_only: bool) -> None:
            relative = posixpath.normpath("/" + path).lstrip("/")
            if not relative or relative == ".":
                relative = "index.html"

            target = (public_root / relative).resolve()
            try:
                target.relative_to(public_root)
            except ValueError:
                return self._send_error(403, tr("errors.forbidden"), head_only)

            if target.is_dir():
                target = target / "index.html"
            if not target.is_file():
                return self._send_error(404, tr("errors.file_not_found"), head_only)

            try:
                body = b"" if head_only else target.read_bytes()
            except OSError:
                return self._send_error(404, tr("errors.file_not_found"), head_only)

            cache = "public, max-age=3600" if relative.startswith("icons/") else "no-cache"
            self._send_bytes(
                200,
                body,
                content_type(target),
                head_only=head_only,
                extra_headers={"Cache-Control": cache},
            )

        def _send_error(self, status: int, message: str, head_only: bool) -> None:
            body = (message + "\n").encode("utf-8")
            self._send_bytes(
                status,
                body,
                "text/plain; charset=utf-8",
                head_only=head_only,
                extra_headers={"Cache-Control": "no-store"},
            )

        def _send_bytes(
            self,
            status: int,
            body: bytes,
            content_type_value: str,
            head_only: bool,
            extra_headers: Optional[dict] = None,
        ) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type_value)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "same-origin")
            for key, value in (extra_headers or {}).items():
                self.send_header(key, value)
            self.end_headers()
            if not head_only and body:
                self.wfile.write(body)

        def log_message(self, fmt: str, *args: Any) -> None:
            logging.info("%s — %s", self.address_string(), fmt % args)

    return HldbHandler


def make_server(settings: Settings) -> ThreadingHTTPServer:
    """Создаёт сервер, готовый к serve_forever()."""
    handler = make_handler(settings)
    server = ThreadingHTTPServer((settings.host, settings.port), handler)
    server.daemon_threads = True
    return server
