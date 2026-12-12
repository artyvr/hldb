"""Валидация записи сервиса."""

from __future__ import annotations

import ipaddress
import re
from typing import Any, Dict, Tuple
from urllib.parse import urlparse

from .i18n import tr

HOSTNAME_RE = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9.-]{0,253}[A-Za-z0-9])?$")
SCHEMES = ("http", "https")


def _text(value: Any, limit: int) -> str:
    return str(value or "").strip()[:limit]


def _validate_host(host: str) -> None:
    try:
        ipaddress.ip_address(host)
        return
    except ValueError:
        pass
    if not HOSTNAME_RE.fullmatch(host) or ".." in host:
        raise ValueError(tr("errors.invalid_host"))


def parse_service(body: Any) -> Dict[str, Any]:
    """Возвращает нормализованную запись; `_icon` удаляется в build_service."""
    if not isinstance(body, dict):
        raise ValueError(tr("errors.required_json"))

    name = _text(body.get("name"), 80)
    if not name:
        raise ValueError(tr("errors.name_host_required"))

    raw_url = _text(body.get("url"), 500)
    parsed_url = urlparse(raw_url) if raw_url else None

    host = _text(body.get("host"), 253)
    if not host and parsed_url:
        host = parsed_url.hostname or ""
    if not host:
        raise ValueError(tr("errors.name_host_required"))
    _validate_host(host)

    scheme = _text(body.get("scheme"), 10).lower()
    if scheme not in SCHEMES:
        scheme = parsed_url.scheme if parsed_url and parsed_url.scheme in SCHEMES else "http"

    port = body.get("port")
    if port in (None, "") and parsed_url and parsed_url.port:
        port = parsed_url.port
    if port in (None, ""):
        port = None
    else:
        try:
            port = int(port)
        except (TypeError, ValueError) as error:
            raise ValueError(tr("errors.invalid_port")) from error
        if not 1 <= port <= 65535:
            raise ValueError(tr("errors.port_range"))

    path = _text(body.get("path"), 200) or (parsed_url.path if parsed_url else "") or "/"
    if not path.startswith("/"):
        path = "/" + path

    service: Dict[str, Any] = {
        "name": name,
        "description": _text(body.get("description"), 120),
        "category": _text(body.get("category"), 40) or "other",
        "host": host,
        "port": port,
        "scheme": scheme,
        "path": path,
    }

    for key in ("url", "checkUrl"):
        value = _text(body.get(key), 500)
        if value:
            service[key] = value

    service["_icon"] = _text(body.get("icon"), 200)
    return service


def build_service(parsed: Dict[str, Any], icon_path: str, downloaded: bool) -> Tuple[dict, bool]:
    service = {key: value for key, value in parsed.items() if key != "_icon"}
    service["icon"] = icon_path
    return service, downloaded
