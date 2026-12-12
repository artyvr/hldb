#!/bin/sh
# Инициализация пустых volume/bind-mount каталогов и запуск приложения.
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"

mkdir -p "$ROOT/data" "$ROOT/logs" "$ROOT/backups" "$ROOT/public/icons"

if [ ! -f "$ROOT/data/services.json" ]; then
    cp "$ROOT/config/services.example.json" "$ROOT/data/services.json"
fi

if [ ! -f "$ROOT/data/settings.json" ]; then
    python3 - "$ROOT" <<'PY'
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
template = root / "config" / "theme.template.json"
defaults = {}
if template.is_file():
    try:
        document = json.loads(template.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        document = {}
    if isinstance(document, dict) and isinstance(document.get("defaults"), dict):
        defaults = document["defaults"]
(root / "data" / "settings.json").write_text(
    json.dumps(defaults, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
PY
fi

exec "$@"
