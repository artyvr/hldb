#!/usr/bin/env bash
# Универсальная установка/обновление HLDB.
# Все параметры вынесены в config/variables.env.
# Переменные окружения HLDB_* (до запуска) имеют приоритет над файлом.
# Зависимости: только Python 3 стандартной библиотеки.
set -euo pipefail

SOURCE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_FILE="$SOURCE/config/variables.env"

# Запоминаем переменные, заданные пользователем до запуска: они важнее файла.
OVERRIDES=""
for name in \
  HLDB_INSTALL_DIR HLDB_SERVICE_NAME HLDB_SERVICE_USER HLDB_SERVICE_GROUP \
  HLDB_PYTHON HLDB_HOST HLDB_PORT HLDB_PUBLIC_DIR HLDB_SERVICES_PATH \
  HLDB_SETTINGS_PATH HLDB_THEME_TEMPLATE_PATH HLDB_BACKGROUNDS_DIR \
  HLDB_ICONS_DIR HLDB_ICON_REPO HLDB_ICON_TIMEOUT HLDB_MAX_ICON_SIZE \
  HLDB_MAX_BODY_SIZE HLDB_MAX_BACKGROUND_SIZE HLDB_PING_TIMEOUT; do
  if [[ -n "${!name+x}" ]]; then
    OVERRIDES="${OVERRIDES:+$OVERRIDES,}$name"
  fi
done
export HLDB_INSTALLER_OVERRIDES="$OVERRIDES"

strip_quotes() {
  local value="$1"
  if (( ${#value} >= 2 )); then
    local first="${value:0:1}"
    local last="${value: -1}"
    if [[ ( "$first" == '"' || "$first" == "'" ) && "$last" == "$first" ]]; then
      value="${value:1:${#value}-2}"
    fi
  fi
  printf '%s' "$value"
}

# Читает KEY=value, не перезаписывая уже заданные переменные окружения.
load_config() {
  local file="$1" line key value
  [[ -f "$file" ]] || return 0
  while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line%$'\r'}"
    line="${line#"${line%%[![:space:]]*}"}"
    line="${line%"${line##*[![:space:]]}"}"
    [[ -z "$line" || "$line" == \#* ]] && continue
    line="${line#export }"
    [[ "$line" == *=* ]] || continue
    key="${line%%=*}"
    value="${line#*=}"
    key="${key//[[:space:]]/}"
    [[ "$key" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] || continue
    value="$(strip_quotes "$value")"
    if [[ -z "${!key+x}" ]]; then
      export "$key=$value"
    fi
  done < "$file"
}

load_config "$CONFIG_FILE"

DEST="${HLDB_DEST:-${HLDB_INSTALL_DIR:-/opt/hldb}}"
PYTHON="${HLDB_PYTHON:-$(command -v python3 || printf '/usr/bin/python3')}"

# Совместимость с прежними установками: если variables.env ещё нет,
# переносим значения из старого config/server.json.
if [[ ! -f "$DEST/config/variables.env" && -f "$DEST/config/server.json" ]]; then
  while IFS='=' read -r key value; do
    [[ -n "$key" ]] || continue
    if [[ ",$OVERRIDES," != *",$key,"* ]]; then
      export "$key=$value"
    fi
  done < <("$PYTHON" - "$DEST/config/server.json" <<'PY'
import json
import sys
from pathlib import Path

mapping = {
    "host": "HLDB_HOST",
    "port": "HLDB_PORT",
    "public_dir": "HLDB_PUBLIC_DIR",
    "services_path": "HLDB_SERVICES_PATH",
    "settings_path": "HLDB_SETTINGS_PATH",
    "theme_template_path": "HLDB_THEME_TEMPLATE_PATH",
    "backgrounds_dir": "HLDB_BACKGROUNDS_DIR",
    "icons_dir": "HLDB_ICONS_DIR",
    "icon_repo": "HLDB_ICON_REPO",
    "icon_timeout": "HLDB_ICON_TIMEOUT",
    "max_icon_size": "HLDB_MAX_ICON_SIZE",
    "max_body_size": "HLDB_MAX_BODY_SIZE",
    "max_background_size": "HLDB_MAX_BACKGROUND_SIZE",
    "ping_timeout": "HLDB_PING_TIMEOUT",
}
try:
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
except (OSError, ValueError):
    data = {}
for key, env_name in mapping.items():
    if key in data:
        print(f"{env_name}={data[key]}")
PY
  )
fi

PORT="${HLDB_PORT:-80}"
SERVICE_NAME="${HLDB_SERVICE_NAME:-hldb}"
SERVICE_USER="${HLDB_SERVICE_USER:-root}"
SERVICE_GROUP="${HLDB_SERVICE_GROUP:-$SERVICE_USER}"

log() { printf '\n==> %s\n' "$*"; }

log "Проверка Python"
"$PYTHON" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else "Нужен Python 3.10+")'

if command -v systemctl >/dev/null 2>&1 && [[ -d /run/systemd/system ]]; then
  HAVE_SYSTEMD=1
else
  HAVE_SYSTEMD=0
fi

log "Остановка текущего экземпляра"
if (( HAVE_SYSTEMD )); then
  systemctl stop "${SERVICE_NAME}.service" >/dev/null 2>&1 || true
else
  "$PYTHON" - "$DEST" <<'PY'
import os
import signal
import sys
from pathlib import Path

pid_file = Path(sys.argv[1]) / "run" / "hldb.pid"
if pid_file.is_file():
    try:
        pid = int(pid_file.read_text(encoding="utf-8").strip())
    except (ValueError, OSError):
        pid = 0
    if pid > 0:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    pid_file.unlink(missing_ok=True)
PY
fi

log "Копирование проекта в $DEST"
"$PYTHON" - "$SOURCE" "$DEST" "$PORT" "$SERVICE_NAME" "$SERVICE_USER" "$SERVICE_GROUP" "$PYTHON" <<'PY'
import json
import os
import shutil
import sys
import time
from pathlib import Path

source = Path(sys.argv[1]).resolve()
destination = Path(sys.argv[2]).resolve()
port = int(sys.argv[3])
service_name = sys.argv[4]
service_user = sys.argv[5]
service_group = sys.argv[6]
python = sys.argv[7]

destination.mkdir(parents=True, exist_ok=True)
variables_path = destination / "config" / "variables.env"
backup = None

if source != destination:
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = destination / "backups" / stamp
    backup.mkdir(parents=True, exist_ok=True)

    # Перед копированием сохраняем пользовательские данные и настройки.
    for relative in (
        "config/variables.env",
        "config/server.json",
        "config/theme.template.json",
        "data/services.json",
        "data/settings.json",
        "public/icons",
        "public/assets/images",
    ):
        original = destination / relative
        if not original.exists():
            continue
        saved = backup / relative
        saved.parent.mkdir(parents=True, exist_ok=True)
        if original.is_dir():
            shutil.copytree(original, saved, dirs_exist_ok=True)
        else:
            shutil.copy2(original, saved)

    for item in source.iterdir():
        if item.name in {
            "backups",
            "logs",
            "run",
            ".git",
            ".github",
            ".venv",
            "venv",
            "__pycache__",
            ".pytest_cache",
            ".mypy_cache",
            ".ruff_cache",
            "node_modules",
        }:
            continue
        target = destination / item.name
        if item.is_dir():
            shutil.copytree(
                item,
                target,
                dirs_exist_ok=True,
                ignore=shutil.ignore_patterns(
                    "__pycache__", "*.pyc", "*.pyo", ".pytest_cache"
                ),
            )
        else:
            shutil.copy2(item, target)

    # Пользовательские версии файлов имеют приоритет над шаблонами.
    for relative in (
        "config/variables.env",
        "config/theme.template.json",
        "data/services.json",
        "data/settings.json",
    ):
        saved = backup / relative
        if saved.is_file():
            shutil.copy2(saved, destination / relative)

    saved_icons = backup / "public" / "icons"
    if saved_icons.is_dir():
        icons = destination / "public" / "icons"
        icons.mkdir(parents=True, exist_ok=True)
        for icon in saved_icons.iterdir():
            if icon.is_file():
                shutil.copy2(icon, icons / icon.name)

    # Загруженные пользователем фоны не входят в исходники — сохраняем их отдельно.
    saved_images = backup / "public" / "assets" / "images"
    if saved_images.is_dir():
        images = destination / "public" / "assets" / "images"
        images.mkdir(parents=True, exist_ok=True)
        for image in saved_images.iterdir():
            if image.is_file() and image.name.startswith("upload-"):
                shutil.copy2(image, images / image.name)

    print(f"Резервная копия: {backup}")
else:
    print("Установка выполняется непосредственно в каталоге проекта")

for relative in (
    "config",
    "data",
    "deploy",
    "hldb",
    "logs",
    "public/icons",
    "run",
    "tests",
    "backups",
):
    (destination / relative).mkdir(parents=True, exist_ok=True)

# Все значения уже приведены к единому виду в shell-части или в окружении.
DEFAULTS = {
    "HLDB_INSTALL_DIR": str(destination),
    "HLDB_SERVICE_NAME": service_name,
    "HLDB_SERVICE_USER": service_user,
    "HLDB_SERVICE_GROUP": service_group,
    "HLDB_PYTHON": python,
    "HLDB_HOST": "0.0.0.0",
    "HLDB_PORT": str(port),
    "HLDB_PUBLIC_DIR": "public",
    "HLDB_SERVICES_PATH": "data/services.json",
    "HLDB_SETTINGS_PATH": "data/settings.json",
    "HLDB_THEME_TEMPLATE_PATH": "config/theme.template.json",
    "HLDB_BACKGROUNDS_DIR": "public/assets/images",
    "HLDB_ICONS_DIR": "public/icons",
    "HLDB_ICON_REPO": "https://raw.githubusercontent.com/homarr-labs/dashboard-icons/main",
    "HLDB_ICON_TIMEOUT": "5",
    "HLDB_MAX_ICON_SIZE": "2000000",
    "HLDB_MAX_BODY_SIZE": "16384",
    "HLDB_MAX_BACKGROUND_SIZE": "10485760",
    "HLDB_PING_TIMEOUT": "2.5",
}

def read_env(path):
    values = {}
    if not path.is_file():
        return values
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key] = value
    return values

def write_env(path, values):
    lines = []
    existing = set()
    if path.is_file():
        for raw in path.read_text(encoding="utf-8").splitlines():
            stripped = raw.strip()
            if stripped and not stripped.startswith("#") and "=" in stripped:
                key = stripped.split("=", 1)[0].strip()
                if key in values:
                    lines.append(f"{key}={values[key]}")
                    existing.add(key)
                    continue
            lines.append(raw)
    for key, value in values.items():
        if key not in existing:
            lines.append(f"{key}={value}")
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

if not variables_path.is_file():
    variables_path.write_text("", encoding="utf-8")

env_values = read_env(variables_path)
for key in DEFAULTS:
    if key in os.environ:
        env_values[key] = os.environ[key]

# Значения установки всегда соответствуют фактическим параметрам этого запуска.
env_values["HLDB_INSTALL_DIR"] = str(destination)
env_values["HLDB_SERVICE_NAME"] = service_name
env_values["HLDB_SERVICE_USER"] = service_user
env_values["HLDB_SERVICE_GROUP"] = service_group
env_values["HLDB_PYTHON"] = python
env_values["HLDB_PORT"] = str(port)

for key, value in DEFAULTS.items():
    env_values.setdefault(key, value)

write_env(variables_path, env_values)

services_path = destination / "data" / "services.json"
if not services_path.is_file():
    shutil.copy2(destination / "config" / "services.example.json", services_path)

settings_path = destination / "data" / "settings.json"
if not settings_path.is_file():
    template_path = destination / "config" / "theme.template.json"
    defaults = {}
    if template_path.is_file():
        try:
            with template_path.open(encoding="utf-8") as stream:
                document = json.load(stream)
            if isinstance(document, dict) and isinstance(document.get("defaults"), dict):
                defaults = document["defaults"]
        except (OSError, ValueError):
            defaults = {}
    with settings_path.open("w", encoding="utf-8") as stream:
        json.dump(defaults, stream, ensure_ascii=False, indent=2)
        stream.write("\n")

# Генерируем systemd-юнит из шаблона под текущий каталог и пользователя.
template_path = destination / "deploy" / "hldb.service.in"
unit_path = destination / "deploy" / f"{service_name}.service"
if template_path.is_file():
    unit = template_path.read_text(encoding="utf-8")
    replacements = {
        "@@INSTALL_DIR@@": str(destination),
        "@@SERVICE_USER@@": service_user,
        "@@SERVICE_GROUP@@": service_group,
        "@@PYTHON@@": python,
    }
    for marker, value in replacements.items():
        unit = unit.replace(marker, value)
    unit_path.write_text(unit, encoding="utf-8")
    print(f"systemd-юнит: {unit_path}")

for path in destination.rglob("*"):
    if path.is_dir():
        os.chmod(path, 0o755)
    elif path.is_file():
        os.chmod(path, 0o644)

for relative in ("install.sh", "reinstall.sh", "run.sh"):
    script = destination / relative
    if script.is_file():
        os.chmod(script, 0o755)

os.chmod(services_path, 0o664)
os.chmod(settings_path, 0o664)
print(f"Файлы установлены: {destination}")
PY

if (( HAVE_SYSTEMD )); then
  log "Регистрация systemd-юнита"
  "$PYTHON" - "$DEST" "$SERVICE_NAME" <<'PY'
import sys
from pathlib import Path

destination = Path(sys.argv[1]).resolve()
service_name = sys.argv[2]
unit = destination / "deploy" / f"{service_name}.service"
target = Path("/etc/systemd/system") / f"{service_name}.service"
if not unit.is_file():
    raise SystemExit(f"Не найден systemd-юнит: {unit}")
if target.is_symlink() or target.exists():
    target.unlink()
target.parent.mkdir(parents=True, exist_ok=True)
target.symlink_to(unit)
print(f"Юнит: {target} -> {unit}")
PY
  systemctl daemon-reload
  systemctl enable "${SERVICE_NAME}.service" >/dev/null
  systemctl restart "${SERVICE_NAME}.service"
else
  log "Запуск без systemd"
  "$PYTHON" - "$DEST" <<'PY'
import subprocess
import sys
from pathlib import Path

destination = Path(sys.argv[1]).resolve()
log_file = (destination / "logs" / "stdout.log").open("ab")
process = subprocess.Popen(
    [str(destination / "run.sh")],
    cwd=str(destination),
    stdout=log_file,
    stderr=subprocess.STDOUT,
    start_new_session=True,
)
(destination / "run" / "hldb.pid").write_text(str(process.pid), encoding="ascii")
print(f"PID: {process.pid}")
PY
fi

log "Проверка HTTP и API"
"$PYTHON" - "$PORT" <<'PY'
import json
import sys
import time
import urllib.request

port = int(sys.argv[1])
base = f"http://127.0.0.1:{port}"
checks = (
    "/api/health",
    "/api/services",
    "/api/settings",
    "/api/theme-template",
    "/api/backgrounds",
    "/api/icons",
    "/",
)

last_error = None
for _ in range(60):
    try:
        with urllib.request.urlopen(base + "/api/health", timeout=1) as response:
            health = json.load(response)
        if health.get("status") == "ok":
            break
    except Exception as error:
        last_error = error
        time.sleep(0.25)
else:
    print(f"HLDB не ответил на /api/health: {last_error}", file=sys.stderr)
    raise SystemExit(1)

for path in checks:
    with urllib.request.urlopen(base + path, timeout=3) as response:
        print(f"{path:18} {response.status} {response.headers.get('Content-Type', '')}")

print("Проверка пройдена")
PY

SERVER_IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
if [[ "$PORT" == "80" ]]; then
  URL="http://${SERVER_IP:-<IP-сервера>}/"
else
  URL="http://${SERVER_IP:-<IP-сервера>}:${PORT}/"
fi

echo
echo "HLDB установлен. Каталог проекта: $DEST"
echo "Открыть: $URL"
echo "Настройки: $DEST/config/variables.env"
echo "Повторная установка: $DEST/reinstall.sh"
