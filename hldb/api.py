"""Слой бизнес-логики API HLDB."""

from __future__ import annotations

import time
from typing import Any, Dict, Tuple

from . import __version__
from .app_settings import AppSettings
from .config import Settings
from .i18n import tr
from .icons import IconResolver
from .icmp import ping_host
from .storage import ServiceNotFoundError, ServiceStore
from .validation import build_service, parse_service


class ApiError(Exception):
    """Ошибка API с кодом HTTP и понятным сообщением."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


class Api:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.store = ServiceStore(
            settings.services_path,
            settings.root / "config" / "services.example.json",
        )
        self.settings_store = AppSettings(settings)
        self.icons = IconResolver(settings, self.settings_store)

    @staticmethod
    def health() -> Dict[str, Any]:
        return {
            "status": "ok",
            "version": __version__,
            "time": int(time.time()),
        }

    def ping(self, host: str) -> Dict[str, Any]:
        return ping_host(host, self.settings.ping_timeout)

    def icons_list(self) -> Dict[str, Any]:
        return self.icons.list()

    def services(self) -> Dict[str, Any]:
        try:
            return self.store.load()
        except (OSError, ValueError) as error:
            raise ApiError(500, tr("errors.read_services", error=str(error))) from error

    def get_app_settings(self) -> Dict[str, Any]:
        try:
            return self.settings_store.load()
        except (OSError, ValueError) as error:
            raise ApiError(500, tr("errors.read_settings", error=str(error))) from error

    def save_app_settings(self, body: Any) -> Tuple[int, Dict[str, Any]]:
        try:
            return 200, self.settings_store.save(body)
        except ValueError as error:
            raise ApiError(400, str(error)) from error
        except OSError as error:
            raise ApiError(500, tr("errors.write_settings", error=str(error))) from error

    def theme_template(self) -> Dict[str, Any]:
        return self.settings_store.template()

    def backgrounds(self) -> Dict[str, Any]:
        return self.settings_store.backgrounds()

    def upload_background(self, data: bytes, content_type: str) -> Tuple[int, Dict[str, Any]]:
        try:
            saved = self.settings_store.save_background(data, content_type)
        except ValueError as error:
            raise ApiError(400, str(error)) from error
        except OSError as error:
            raise ApiError(500, tr("errors.write_background", error=str(error))) from error
        return 201, saved

    def reset_app_settings(self) -> Dict[str, Any]:
        try:
            return self.settings_store.reset()
        except ValueError as error:
            raise ApiError(400, str(error)) from error
        except OSError as error:
            raise ApiError(500, tr("errors.write_settings", error=str(error))) from error

    def add_service(self, body: Any) -> Tuple[int, Dict[str, Any]]:
        service, downloaded = self._prepare(body)
        try:
            config = self.store.add(service)
        except (OSError, ValueError) as error:
            raise ApiError(500, tr("errors.write_services", error=str(error))) from error
        return 201, {
            "ok": True,
            "index": len(config["services"]) - 1,
            "service": service,
            "icon_downloaded": downloaded,
        }

    def update_service(self, index: int, body: Any) -> Tuple[int, Dict[str, Any]]:
        service, downloaded = self._prepare(body)
        try:
            self.store.update(index, service)
        except ServiceNotFoundError as error:
            raise ApiError(404, str(error)) from error
        except (OSError, ValueError) as error:
            raise ApiError(500, tr("errors.write_services", error=str(error))) from error
        return 200, {
            "ok": True,
            "index": index,
            "service": service,
            "icon_downloaded": downloaded,
        }

    def delete_service(self, index: int) -> Tuple[int, Dict[str, Any]]:
        try:
            result = self.store.delete(index)
        except ServiceNotFoundError as error:
            raise ApiError(404, str(error)) from error
        except (OSError, ValueError) as error:
            raise ApiError(500, tr("errors.write_services", error=str(error))) from error
        return 200, {
            "ok": True,
            "index": index,
            "service": result["removed"],
            "count": len(result["config"]["services"]),
        }

    def _prepare(self, body: Any) -> Tuple[dict, bool]:
        try:
            parsed = parse_service(body)
            return build_service(parsed, *self.icons.resolve(parsed["_icon"], parsed["name"]))
        except ValueError as error:
            raise ApiError(400, str(error)) from error
