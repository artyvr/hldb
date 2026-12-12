#!/usr/bin/env bash
# Прямой запуск HLDB без systemd.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
exec python3 -m hldb "$@"
