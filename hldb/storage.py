"""Атомарное хранение services.json внутри каталога проекта."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

from .i18n import tr


class ServiceNotFoundError(IndexError):
    pass


class ServiceStore:
    def __init__(self, path: Path, seed_path: Optional[Path] = None) -> None:
        self.path = path
        self.seed_path = seed_path

    def _seed_if_missing(self) -> None:
        """Создаёт services.json из примера при первом запуске."""
        if self.path.exists() or not self.seed_path or not self.seed_path.is_file():
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.seed_path, self.path)

    def load(self) -> Dict[str, Any]:
        self._seed_if_missing()
        with self.path.open(encoding="utf-8") as stream:
            config = json.load(stream)
        if not isinstance(config, dict) or not isinstance(config.get("services"), list):
            raise ValueError(tr("errors.services_format"))
        return config

    def save(self, config: Dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(
            prefix=".services.", suffix=".tmp", dir=str(self.path.parent)
        )
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                json.dump(config, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(temporary, 0o664)
            os.replace(temporary, str(self.path))
        except Exception:
            Path(temporary).unlink(missing_ok=True)
            raise

    def add(self, service: Dict[str, Any]) -> Dict[str, Any]:
        config = self.load()
        config["services"].append(service)
        self.save(config)
        return config

    def update(self, index: int, service: Dict[str, Any]) -> Dict[str, Any]:
        config = self.load()
        services = config["services"]
        if not 0 <= index < len(services):
            raise ServiceNotFoundError(tr("errors.service_not_found"))
        services[index] = service
        self.save(config)
        return config

    def delete(self, index: int) -> Dict[str, Any]:
        config = self.load()
        services = config["services"]
        if not 0 <= index < len(services):
            raise ServiceNotFoundError(tr("errors.service_not_found"))
        removed = services.pop(index)
        self.save(config)
        return {"config": config, "removed": removed}
