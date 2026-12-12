"""Локальные иконки и безопасное скачивание из настраиваемого источника."""

from __future__ import annotations

import os
import re
import urllib.request
from pathlib import Path
from typing import TYPE_CHECKING, List, Optional, Tuple
from urllib.parse import urlparse

from .config import Settings
from .i18n import tr

if TYPE_CHECKING:
    from .app_settings import AppSettings

ALLOWED_HOSTS = ("raw.githubusercontent.com", "github.com")
ICON_FILE_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,120}\.(svg|png|webp)$")
ICON_NAME_RE = re.compile(r"^[A-Za-z0-9._/-]{1,200}$")
IMAGE_SUFFIXES = (".svg", ".png", ".webp")


class IconResolver:
    def __init__(
        self, settings: Settings, app_settings: Optional["AppSettings"] = None
    ) -> None:
        self.settings = settings
        self.app_settings = app_settings
        self.directory = settings.icons_dir

    def list(self) -> dict:
        try:
            names = sorted(
                item.name
                for item in self.directory.iterdir()
                if item.is_file() and item.suffix.lower() in IMAGE_SUFFIXES
            )
        except OSError:
            names = []
        return {"icons": names}

    def resolve(self, icon: str, name: str) -> Tuple[str, bool]:
        icon = str(icon or "").strip()

        if icon.startswith(("http://", "https://")):
            return self._resolve_url(icon)

        if icon:
            relative = icon[len("icons/"):] if icon.startswith("icons/") else icon
            filename = Path(relative).name
            if not ICON_NAME_RE.fullmatch(filename):
                raise ValueError(tr("errors.icon_path"))
            candidates = [filename]
            if not filename.lower().endswith(IMAGE_SUFFIXES):
                candidates.extend(filename + ext for ext in IMAGE_SUFFIXES)
            for candidate in candidates:
                if (self.directory / candidate).is_file():
                    return "icons/" + candidate, False

        for candidate in self._candidates(icon, name):
            for ext in (".svg", ".png"):
                filename = candidate + ext
                if (self.directory / filename).is_file():
                    return "icons/" + filename, False
                if self._download(filename):
                    return "icons/" + filename, True

        raise ValueError(tr("errors.icon_missing"))

    def _resolve_url(self, url: str) -> Tuple[str, bool]:
        parsed = urlparse(url)
        hostname = (parsed.hostname or "").lower()
        if hostname not in self._allowed_hosts():
            raise ValueError(tr("errors.icon_url_source"))

        filename = Path(parsed.path).name.lower()
        if not ICON_FILE_RE.fullmatch(filename):
            raise ValueError(tr("errors.icon_filename"))

        if (self.directory / filename).is_file():
            return "icons/" + filename, False
        if self._download(filename, url):
            return "icons/" + filename, True
        raise ValueError(tr("errors.icon_download"))

    def _icon_repo(self) -> str:
        repo = ""
        if self.app_settings is not None:
            try:
                repo = str(self.app_settings.load().get("iconRepo") or "")
            except (OSError, ValueError):
                repo = ""
        return (repo or self.settings.icon_repo).rstrip("/")

    def _allowed_hosts(self) -> set[str]:
        hosts = set(ALLOWED_HOSTS)
        hostname = (urlparse(self._icon_repo()).hostname or "").lower()
        if hostname:
            hosts.add(hostname)
        return hosts

    def _repo_urls(self, filename: str) -> List[str]:
        repository = self._icon_repo()
        if not repository:
            return []
        extension = filename.rsplit(".", 1)[-1]
        base = filename[: -(len(extension) + 1)]
        folder = "svg" if extension == "svg" else "png"
        if any(token in repository for token in ("{name}", "{ext}", "{folder}")):
            return [
                repository.replace("{name}", base)
                .replace("{ext}", extension)
                .replace("{folder}", folder)
            ]
        if (urlparse(repository).hostname or "").lower() in ALLOWED_HOSTS:
            return [repository + "/" + folder + "/" + filename]
        return [
            repository + "/" + folder + "/" + filename,
            repository + "/" + filename,
        ]

    def _candidates(self, icon: str, name: str) -> List[str]:
        result: List[str] = []
        for source in (icon, name):
            if not source:
                continue
            source = str(source)
            values = (
                self._slug(source),
                self._slug(source.split()[0]) if source.split() else "",
                re.sub(r"[^a-z0-9]", "", source.lower()),
            )
            for value in values:
                if value and value not in result:
                    result.append(value)
        return result[:6]

    @staticmethod
    def _slug(value: str) -> str:
        value = re.sub(r"\.(svg|png|webp)$", "", str(value).strip().lower())
        return re.sub(r"[^a-z0-9]+", "-", value).strip("-")

    def _download(self, filename: str, url: Optional[str] = None) -> bool:
        if not ICON_FILE_RE.fullmatch(filename):
            return False

        targets = [url] if url else self._repo_urls(filename)
        for target in targets:
            if target and self._download_url(filename, target):
                return True
        return False

    def _download_url(self, filename: str, url: str) -> bool:
        request = urllib.request.Request(url, headers={"User-Agent": "hldb/3.0"})
        try:
            with urllib.request.urlopen(request, timeout=self.settings.icon_timeout) as response:
                data = response.read(self.settings.max_icon_size + 1)
        except Exception:
            return False

        if not data or len(data) > self.settings.max_icon_size:
            return False
        if filename.endswith(".svg") and b"<svg" not in data[:1024].lower():
            return False
        if filename.endswith(".png") and not data.startswith(b"\x89PNG\r\n\x1a\n"):
            return False
        if filename.endswith(".webp") and data[8:12] != b"WEBP":
            return False

        self.directory.mkdir(parents=True, exist_ok=True)
        temporary = self.directory / ("." + filename + ".tmp")
        try:
            with temporary.open("wb") as stream:
                stream.write(data)
            os.chmod(str(temporary), 0o644)
            os.replace(str(temporary), str(self.directory / filename))
        except OSError:
            temporary.unlink(missing_ok=True)
            return False
        return True
