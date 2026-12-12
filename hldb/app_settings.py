"""Настройки приложения: отдельный файл data/settings.json.

Сюда вынесены заголовок, подзаголовок, их видимость, интервал обновления,
источник иконок, фон и цветовая схема. services.json остаётся только списком
сервисов.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from .config import Settings
from .i18n import DEFAULT_LANGUAGE, clean_language, tr

HEX_RE = re.compile(r"^(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
BACKGROUND_RE = re.compile(
    r"^assets/images/[A-Za-z0-9._-]{1,120}\.(jpg|jpeg|png|webp|svg)$"
)
UPLOAD_FORMATS = ("image/jpeg", "image/png", "image/webp")
LEGACY_KEYS = ("title", "subtitle", "refreshInterval")

FALLBACK_TEMPLATE: Dict[str, Any] = {
    "version": 1,
    "defaults": {
        "title": "Локальные сервисы",
        "subtitle": "Панель доступа к сервисам домашней сети",
        "showHeading": False,
        "refreshInterval": 60,
        "language": DEFAULT_LANGUAGE,
        "background": "assets/images/background.jpg",
        "backgroundBlur": 14,
        "themeName": "lasthorizon",
        "theme": {
            "bg": "#0c0b0c",
            "bgDeep": "#080708",
            "surface": "#201b1e",
            "surfaceSolid": "#0c0b0c",
            "text": "#fafcfb",
            "muted": "#797b80",
            "border": "#d6d3de",
            "accent": "#b59790",
            "accent2": "#a5a0b6",
            "online": "#87a9b0",
            "offline": "#c38b7b",
            "checking": "#e2c1b8",
        },
    },
    "colors": [],
}


class AppSettings:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.path = settings.settings_path
        self.template_path = settings.theme_template_path
        self.backgrounds_dir = settings.backgrounds_dir

    def template(self) -> Dict[str, Any]:
        data = self._read(self.template_path)
        if not isinstance(data, dict) or not isinstance(data.get("defaults"), dict):
            data = copy.deepcopy(FALLBACK_TEMPLATE)
        else:
            data = copy.deepcopy(data)
        defaults = data.setdefault("defaults", {})
        defaults.setdefault("showHeading", False)
        defaults.setdefault("language", DEFAULT_LANGUAGE)
        defaults.setdefault("backgroundBlur", 14)
        if not defaults.get("iconRepo"):
            defaults["iconRepo"] = self.settings.icon_repo
        if not isinstance(data.get("colors"), list):
            data["colors"] = []
        return data

    def load(self) -> Dict[str, Any]:
        template = self.template()
        data = self._read(self.path)
        if not isinstance(data, dict):
            data = {}

        # Переносим старые поля из services.json в отдельный файл настроек.
        services = self._read(self.settings.services_path)
        if isinstance(services, dict):
            migrated: Dict[str, Any] = {}
            for key in LEGACY_KEYS:
                if key in services:
                    migrated[key] = services.pop(key)
            if migrated:
                self._atomic_write(self.settings.services_path, services)
                for key, value in migrated.items():
                    data.setdefault(key, value)

        normalized = self.normalize(data, template)
        if data != normalized or not self.path.is_file():
            self._atomic_write(self.path, normalized)
        return normalized

    def save(self, payload: Any) -> Dict[str, Any]:
        normalized = self.normalize(payload, self.template())
        self._atomic_write(self.path, normalized)
        return normalized

    def reset(self) -> Dict[str, Any]:
        """Возвращает все настройки приложения к значениям из шаблона."""
        template = self.template()
        defaults = copy.deepcopy(template.get("defaults") or {})
        if not isinstance(defaults, dict):
            defaults = {}
        defaults.setdefault("iconRepo", self.settings.icon_repo)
        normalized = self.normalize(defaults, template)
        self._atomic_write(self.path, normalized)
        return normalized

    def backgrounds(self) -> Dict[str, Any]:
        template = self.template()
        default = str(template["defaults"].get("background", ""))
        items = []
        try:
            names = sorted(
                item.name
                for item in self.backgrounds_dir.iterdir()
                if item.is_file()
                and item.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".svg")
            )
        except OSError:
            names = []

        for name in names:
            path = "assets/images/" + name
            items.append({"path": path, "name": name, "default": path == default})
        return {
            "backgrounds": items,
            "default": default,
            "maxSize": self.settings.max_background_size,
            "formats": list(UPLOAD_FORMATS),
        }

    def save_background(self, data: bytes, content_type: str = "") -> Dict[str, Any]:
        """Сохраняет загруженное изображение с безопасным именем.

        Расширение определяется по сигнатуре файла, а не по заголовку запроса:
        так нельзя сохранить HTML или скрипт под видом изображения.
        """
        if not data:
            raise ValueError(tr("errors.background_empty"))
        if len(data) > self.settings.max_background_size:
            raise ValueError(tr("errors.background_too_large"))

        extension = self._image_extension(data)
        if not extension:
            raise ValueError(tr("errors.background_type"))

        name = "upload-" + hashlib.sha256(data).hexdigest()[:16] + "." + extension
        target = self.backgrounds_dir / name
        path = "assets/images/" + name
        if not target.is_file():
            self._atomic_write_bytes(target, data)
        return {"ok": True, "path": path, "name": name, "size": len(data)}

    @staticmethod
    def _image_extension(data: bytes) -> Optional[str]:
        if data.startswith(b"\xff\xd8\xff"):
            return "jpg"
        if data.startswith(b"\x89PNG\r\n\x1a\n"):
            return "png"
        if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            return "webp"
        return None

    def normalize(self, payload: Any, template: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        template = template or self.template()
        defaults = template.get("defaults") or FALLBACK_TEMPLATE["defaults"]
        if not isinstance(payload, dict):
            raise ValueError(tr("errors.settings_object"))

        title = str(payload.get("title", defaults.get("title", "")) or "").strip()[:120]
        if not title:
            title = str(defaults.get("title", "HLDB"))

        subtitle = str(payload.get("subtitle", defaults.get("subtitle", "")) or "").strip()[:180]

        show_heading = payload.get("showHeading", defaults.get("showHeading", False))
        if isinstance(show_heading, str):
            show_heading = show_heading.strip().lower() in ("1", "true", "yes", "on")
        else:
            show_heading = bool(show_heading)

        try:
            refresh = int(payload.get("refreshInterval", defaults.get("refreshInterval", 60)))
        except (TypeError, ValueError):
            refresh = int(defaults.get("refreshInterval", 60))
        refresh = max(15, min(86400, refresh))

        icon_repo = str(
            payload.get("iconRepo", defaults.get("iconRepo") or self.settings.icon_repo) or ""
        ).strip()
        if not icon_repo:
            icon_repo = self.settings.icon_repo
        icon_repo = self._validate_icon_repo(icon_repo)

        language = clean_language(
            payload.get("language", defaults.get("language", DEFAULT_LANGUAGE))
        )

        background = str(payload.get("background", defaults.get("background", "")) or "").strip()
        if not background:
            background = str(defaults.get("background", ""))
        self._validate_background(background)

        try:
            background_blur = int(
                payload.get("backgroundBlur", defaults.get("backgroundBlur", 14))
            )
        except (TypeError, ValueError):
            try:
                background_blur = int(defaults.get("backgroundBlur", 14))
            except (TypeError, ValueError):
                background_blur = 14
        background_blur = max(0, min(40, background_blur))

        theme_name = str(payload.get("themeName", defaults.get("themeName", "")) or "").strip()[:60]
        if not theme_name:
            theme_name = str(defaults.get("themeName", "custom"))

        default_theme = defaults.get("theme") or {}
        definitions = [item for item in (template.get("colors") or []) if isinstance(item, dict)]
        user_theme = payload.get("theme")
        if user_theme is None:
            user_theme = {}
        if not isinstance(user_theme, dict):
            raise ValueError(tr("errors.theme_object"))

        theme_keys = list(default_theme.keys())
        for definition in definitions:
            key = str(definition.get("key") or "").strip()
            if key and key not in theme_keys:
                theme_keys.append(key)

        theme: Dict[str, str] = {}
        for key in theme_keys:
            if key in default_theme:
                fallback = default_theme[key]
            else:
                definition = next(
                    (item for item in definitions if str(item.get("key")) == key), {}
                )
                fallback = definition.get("default", "#b59790")
            value = user_theme.get(key, fallback)
            theme[key] = self._hex(value, key, str(fallback))

        return {
            "title": title,
            "subtitle": subtitle,
            "showHeading": show_heading,
            "refreshInterval": refresh,
            "language": language,
            "iconRepo": icon_repo,
            "background": background,
            "backgroundBlur": background_blur,
            "themeName": theme_name,
            "theme": theme,
        }

    @staticmethod
    def _validate_icon_repo(value: str) -> str:
        value = str(value or "").strip()
        if not value:
            raise ValueError(tr("errors.icon_repo_required"))
        if len(value) > 500:
            raise ValueError(tr("errors.icon_repo_too_long"))
        if any(char.isspace() for char in value):
            raise ValueError(tr("errors.icon_repo_spaces"))
        parsed = urlparse(value)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError(tr("errors.icon_repo_http"))
        if parsed.username or parsed.password:
            raise ValueError(tr("errors.icon_repo_credentials"))
        if parsed.query or parsed.fragment:
            raise ValueError(tr("errors.icon_repo_query"))
        return value.rstrip("/")

    def _validate_background(self, background: str) -> None:
        if not BACKGROUND_RE.fullmatch(background):
            raise ValueError(tr("errors.background_path"))
        target = (self.settings.public_dir / background).resolve()
        try:
            target.relative_to(self.settings.public_dir.resolve())
        except ValueError as error:
            raise ValueError(tr("errors.background_path")) from error
        if not target.is_file():
            raise ValueError(tr("errors.background_missing"))

    @staticmethod
    def _hex(value: Any, key: str, fallback: str) -> str:
        text = str(value or "").strip().lower()
        if not text:
            text = str(fallback).strip().lower()
        text = text[1:] if text.startswith("#") else text
        if not HEX_RE.fullmatch(text):
            raise ValueError(tr("errors.color_invalid", key=key))
        if len(text) == 3:
            text = "".join(char * 2 for char in text)
        return "#" + text

    @staticmethod
    def _read(path: Path) -> Any:
        try:
            with path.open(encoding="utf-8") as stream:
                return json.load(stream)
        except (OSError, json.JSONDecodeError):
            return None

    @staticmethod
    def _atomic_write(path: Path, data: Dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(
            prefix="." + path.name + ".", suffix=".tmp", dir=str(path.parent)
        )
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                json.dump(data, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(temporary, 0o664)
            os.replace(temporary, str(path))
        except Exception:
            Path(temporary).unlink(missing_ok=True)
            raise

    @staticmethod
    def _atomic_write_bytes(path: Path, data: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(
            prefix="." + path.name + ".", suffix=".tmp", dir=str(path.parent)
        )
        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(temporary, 0o644)
            os.replace(temporary, str(path))
        except Exception:
            Path(temporary).unlink(missing_ok=True)
            raise
