"""Конфигурация HLDB: единый файл config/variables.env + переменные окружения.

Все настройки проекта вынесены в один файл. Приложение читает его напрямую,
а install.sh использует те же значения для установки и systemd-юнита.
Переменные окружения с именами HLDB_* имеют приоритет над файлом.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = ROOT / "config" / "variables.env"
LEGACY_CONFIG_PATH = ROOT / "config" / "server.json"


def _resolve(value: Any, fallback: Any) -> Path:
    path = Path(str(value or fallback))
    return path if path.is_absolute() else ROOT / path


def _pick(data: Dict[str, Any], env_name: str, key: str, default: Any) -> Any:
    """Приоритет: переменная окружения -> файл (HLDB_*) -> файл (короткий ключ)."""
    if env_name in os.environ:
        return os.environ[env_name]
    if env_name in data:
        return data[env_name]
    if key in data:
        return data[key]
    return default


def _parse_env(text: str) -> Dict[str, str]:
    """Разбирает простой KEY=value без внешних зависимостей."""
    data: Dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if not key or not key.replace("_", "").isalnum():
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        data[key] = value
    return data


def _read_document(path: Path) -> Dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        loaded = json.loads(text)
        return loaded if isinstance(loaded, dict) else {}
    return _parse_env(text)


class Settings:
    """Все пути абсолютные и находятся внутри корня проекта."""

    def __init__(self, data: Optional[Dict[str, Any]] = None) -> None:
        data = data or {}

        self.root = ROOT
        self.install_dir = Path(
            str(_pick(data, "HLDB_INSTALL_DIR", "install_dir", ROOT))
        )
        self.service_name = str(
            _pick(data, "HLDB_SERVICE_NAME", "service_name", "hldb")
        )
        self.service_user = str(
            _pick(data, "HLDB_SERVICE_USER", "service_user", "root")
        )
        self.service_group = str(
            _pick(data, "HLDB_SERVICE_GROUP", "service_group", "root")
        )
        self.python = str(
            _pick(data, "HLDB_PYTHON", "python", "/usr/bin/python3")
        )

        self.host = str(_pick(data, "HLDB_HOST", "host", "0.0.0.0"))
        self.port = int(_pick(data, "HLDB_PORT", "port", 80))
        self.public_dir = _resolve(
            _pick(data, "HLDB_PUBLIC_DIR", "public_dir", "public"), "public"
        )
        self.services_path = _resolve(
            _pick(data, "HLDB_SERVICES_PATH", "services_path", "data/services.json"),
            "data/services.json",
        )
        self.settings_path = _resolve(
            _pick(data, "HLDB_SETTINGS_PATH", "settings_path", "data/settings.json"),
            "data/settings.json",
        )
        self.theme_template_path = _resolve(
            _pick(
                data,
                "HLDB_THEME_TEMPLATE_PATH",
                "theme_template_path",
                "config/theme.template.json",
            ),
            "config/theme.template.json",
        )
        self.backgrounds_dir = _resolve(
            _pick(
                data,
                "HLDB_BACKGROUNDS_DIR",
                "backgrounds_dir",
                "public/assets/images",
            ),
            "public/assets/images",
        )
        self.icons_dir = _resolve(
            _pick(data, "HLDB_ICONS_DIR", "icons_dir", "public/icons"),
            "public/icons",
        )
        self.icon_repo = str(
            _pick(
                data,
                "HLDB_ICON_REPO",
                "icon_repo",
                "https://raw.githubusercontent.com/homarr-labs/dashboard-icons/main",
            )
        )
        self.icon_timeout = float(
            _pick(data, "HLDB_ICON_TIMEOUT", "icon_timeout", 5)
        )
        self.max_icon_size = int(
            _pick(data, "HLDB_MAX_ICON_SIZE", "max_icon_size", 2_000_000)
        )
        self.max_body_size = int(
            _pick(data, "HLDB_MAX_BODY_SIZE", "max_body_size", 16_384)
        )
        self.max_background_size = int(
            _pick(
                data,
                "HLDB_MAX_BACKGROUND_SIZE",
                "max_background_size",
                10_485_760,
            )
        )
        self.ping_timeout = float(
            _pick(data, "HLDB_PING_TIMEOUT", "ping_timeout", 2.5)
        )

    @classmethod
    def load(cls) -> "Settings":
        path = Path(str(os.environ.get("HLDB_CONFIG", DEFAULT_CONFIG_PATH)))
        if not path.is_absolute():
            path = ROOT / path
        if not path.is_file() and path == DEFAULT_CONFIG_PATH:
            # Совместимость с прежними установками: config/server.json.
            path = LEGACY_CONFIG_PATH
        data: Dict[str, Any] = {}
        if path.is_file():
            try:
                data = _read_document(path)
            except (OSError, ValueError):
                data = {}
        return cls(data)
