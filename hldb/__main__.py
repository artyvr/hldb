"""Точка входа: python3 -m hldb из каталога установки."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from . import __version__
from .config import Settings
from .http_server import make_server


def setup_logging(root: Path) -> None:
    logs_dir = root / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s: %(message)s", "%Y-%m-%d %H:%M:%S"
    )

    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    stream = logging.StreamHandler(sys.stdout)
    stream.setFormatter(formatter)
    logger.addHandler(stream)

    try:
        file_handler = logging.FileHandler(logs_dir / "hldb.log", encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError as error:
        logger.warning("Не удалось открыть лог-файл: %s", error)


def main() -> int:
    settings = Settings.load()
    setup_logging(settings.root)
    logging.info("HLDB %s: старт на %s:%s", __version__, settings.host, settings.port)

    try:
        server = make_server(settings)
    except OSError as error:
        logging.error("Не удалось запустить сервер: %s", error)
        if getattr(error, "errno", None) == 13:
            logging.error("Запустите от root или разрешите порт <1024 через CAP_NET_BIND_SERVICE")
        return 1

    try:
        server.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        logging.info("Остановка по Ctrl+C")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
