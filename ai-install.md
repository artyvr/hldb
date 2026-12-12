# Инструкция для автоматической установки hldb нейросетью/агентом

Этот файл предназначен для AI-агентов, которые должны установить или обновить
`hldb` автоматически. Человеку достаточно `readme.md` и `reinstall.sh`.

## Исходные данные

Все параметры проекта находятся в `config/variables.env`. Агент должен сначала
прочитать этот файл, а затем при необходимости изменить значения под целевую
машину.

Для примеров ниже используются условные данные:

```text
сервер:   192.0.2.10
пользователь: admin
пароль:   change-me          # только пример, не реальный пароль
каталог:  /opt/hldb
```

Реальные адрес, пользователя и способ аутентификации агент получает от
владельца проекта. Не сохраняйте пароли в исходники и документацию; используйте
SSH-ключ или штатное хранилище секретов.

## Цель и жёсткие ограничения

- Каталог установки задаётся `HLDB_INSTALL_DIR` (по умолчанию `/opt/hldb`).
- Все файлы проекта должны находиться внутри этого каталога.
- Не изменяйте чужие серверы и сервисы, если это не входит в задачу.
- Не использовать nginx, Apache, curl, pip, Node.js, `/usr/bin/ping` и любые
  сторонние Python-пакеты.
- Для проверки HTTP использовать стандартную библиотеку Python
  `urllib.request`.
- Установка должна быть идемпотентной: повторный запуск не теряет данные.
- Перед установкой проверять и при необходимости менять только
  `config/variables.env`, а не код приложения.

## Что должен сделать агент

1. Прочитать `config/variables.env` и уточнить у владельца значения, если они
   не подходят для целевой машины.
2. Проверить доступность сервера, версию Python и состояние порта.
3. Подготовить архив исходников локально.
4. Скопировать архив на сервер и распаковать в каталог установки.
5. Запустить `install.sh` (или `reinstall.sh`).
6. Проверить API и главную страницу через Python.

## Шаг 1. Проверка переменных

```bash
cd hldb
cat config/variables.env
```

Обязательно проверьте:

- `HLDB_INSTALL_DIR` — свободный каталог на сервере;
- `HLDB_PORT` — свободный порт (для порта ниже 1024 нужен root);
- `HLDB_SERVICE_USER` и `HLDB_SERVICE_GROUP` — пользователь сервиса;
- `HLDB_PYTHON` — существующий Python 3.10+;
- пути `HLDB_*_PATH` и `HLDB_*_DIR` — относительно каталога установки.

## Шаг 2. Подготовка локального архива

```bash
python3 -m unittest discover -s tests -q
bash -n install.sh reinstall.sh run.sh
python3 -m py_compile hldb/*.py
tar --exclude='__pycache__' --exclude='*.pyc' --exclude='logs/*.log' \
    --exclude='run/*.pid' --exclude='backups/*' -czf /tmp/hldb.tar.gz .
```

Если тесты не проходят — остановиться и исправить код, не разворачивать.

## Шаг 3. Проверка целевого сервера

Подставьте свои адрес и пользователя. Ниже — только пример.

```bash
ssh admin@192.0.2.10 \
  'python3 --version; (ss -ltnp 2>/dev/null || true) | grep ":80 " || echo "port 80 free"; ls -ld /opt/hldb 2>/dev/null || echo "hldb absent"'
```

Ожидаемо: Python 3.10+, порт свободен или занят предыдущим `hldb`,
`/opt/hldb` отсутствует или уже содержит проект.

Если SSH-ключ сменился, удалите устаревшую запись только для своего сервера:

```bash
ssh-keygen -f /root/.ssh/known_hosts -R '192.0.2.10' >/dev/null 2>&1 || true
```

## Шаг 4. Копирование и установка

```bash
scp /tmp/hldb.tar.gz admin@192.0.2.10:/tmp/hldb.tar.gz

ssh admin@192.0.2.10 \
  'sudo mkdir -p /opt/hldb && sudo tar -xzf /tmp/hldb.tar.gz -C /opt/hldb && sudo /opt/hldb/install.sh'
```

Если каталог установки другой, замените `/opt/hldb` на значение
`HLDB_INSTALL_DIR`. `install.sh` сам остановит старый процесс, сделает backup,
скопирует файлы, сохранит пользовательские конфигурацию, данные и иконки,
сгенерирует systemd-юнит и проверит API.

Для обновления уже установленного проекта:

```bash
ssh admin@192.0.2.10 'sudo /opt/hldb/reinstall.sh'
```

## Шаг 5. Проверка без curl

Используйте порт из `HLDB_PORT` (в примере — 80):

```bash
ssh admin@192.0.2.10 \
  'python3 - <<"PY"
import json, urllib.request
base = "http://127.0.0.1"
for path in (
    "/api/health", "/api/services", "/api/settings",
    "/api/theme-template", "/api/backgrounds", "/api/icons", "/",
):
    with urllib.request.urlopen(base + path, timeout=5) as response:
        body = response.read()
        print(path, response.status, response.headers.get("Content-Type"), len(body))
health = json.load(urllib.request.urlopen(base + "/api/health", timeout=5))
assert health["status"] == "ok", health
print("HLDB OK", health["version"])
PY'
```

Проверка сохранения настроек (после неё вернуть исходные значения):

```bash
ssh admin@192.0.2.10 \
  'python3 - <<"PY"
import json, urllib.request
base = "http://127.0.0.1/api/settings"
original = json.load(urllib.request.urlopen(base, timeout=5))
changed = json.loads(json.dumps(original))
changed["title"] = "Проверка настроек"
request = urllib.request.Request(
    base,
    data=json.dumps(changed, ensure_ascii=False).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(request, timeout=5) as response:
    saved = json.load(response)
assert saved["title"] == "Проверка настроек", saved
request = urllib.request.Request(
    base,
    data=json.dumps(original, ensure_ascii=False).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(request, timeout=5) as response:
    restored = json.load(response)
assert restored["title"] == original["title"], restored
print("Settings OK", restored["background"], restored["themeName"])
PY'
```

Дополнительно проверить пинг (RAW-сокет от root). Хост возьмите из своего
списка сервисов; ниже пример:

```bash
ssh admin@192.0.2.10 \
  'python3 - <<"PY"
import json, urllib.parse, urllib.request
host = "192.0.2.20"
url = "http://127.0.0.1/api/ping?" + urllib.parse.urlencode({"host": host})
print(json.load(urllib.request.urlopen(url, timeout=8)))
PY'
```

`ok: false` — нормально, если хост недоступен; важно, чтобы не было
`no raw socket permission`.

## Шаг 6. Проверить статус сервиса

Имя сервиса берётся из `HLDB_SERVICE_NAME` (по умолчанию `hldb`):

```bash
ssh admin@192.0.2.10 \
  'systemctl is-active hldb.service; systemctl is-enabled hldb.service; tail -20 /opt/hldb/logs/hldb.log'
```

Если systemd отсутствует, проверить `run/hldb.pid` и процесс.

## Вариант с Docker

Docker-запуск не обязателен и не заменяет bare-metal установку. Если на машине
есть Docker Compose:

```bash
cd hldb
docker compose up -d --build
docker compose ps
docker compose logs --tail=50 hldb
```

Проверка API:

```bash
python3 - <<'PY'
import json, urllib.request
with urllib.request.urlopen("http://127.0.0.1/api/health", timeout=5) as r:
    print(r.status, json.load(r))
PY
```

Контейнер слушает `80`, наружу порт задаётся `HLDB_HTTP_PORT`. Данные
сохраняются в `./data`, `./logs`, `./backups`, `./public/icons` и
`./public/assets/images` (включая загруженные фоны). Для ICMP в
`docker-compose.yml` уже добавлены `NET_RAW` и `NET_BIND_SERVICE`.

Если образ уже опубликован, вместо локальной сборки можно использовать
`docker-compose.hub.yml`:

```bash
cp .env.example .env
docker compose -f docker-compose.hub.yml pull
docker compose -f docker-compose.hub.yml up -d
```

Тег задаётся в `HLDB_IMAGE_TAG`, репозиторий — в `HLDB_IMAGE_REPO`
(по умолчанию `artyvr/hldb`). В этом варианте иконки и фоны хранятся в
именованных томах `hldb-icons` и `hldb-backgrounds`.

## Готовый промпт для агента

```text
Установи hldb на сервер из параметров задачи, используя config/variables.env.
Не меняй код приложения: при необходимости поправь только переменные
HLDB_INSTALL_DIR, HLDB_PORT, HLDB_SERVICE_USER, HLDB_PYTHON и пути.
Используй только Python 3 стандартной библиотеки: без nginx, curl, ping, pip.
Скопируй /tmp/hldb.tar.gz, распакуй в каталог установки, запусти install.sh.
Проверь /api/health, /api/services, /api/settings, /api/theme-template,
/api/backgrounds, /api/icons и / через urllib.request.
Проверь сохранение и восстановление настроек через POST /api/settings.
Проверь ICMP через /api/ping для одного из хостов services.json.
Не записывай пароли и реальные адреса в исходники и документацию.
```

## Возможные проблемы и действия агента

- **`REMOTE HOST IDENTIFICATION HAS CHANGED`** — удалить устаревшую запись
  `ssh-keygen -R '<адрес-сервера>'` и повторить подключение.
- **`Address already in use`** — вызвать `reinstall.sh` ещё раз; он остановит
  предыдущий экземпляр.
- **`no raw socket permission`** — запускать от root или выдать `CAP_NET_RAW`.
- **API отвечает, страница пустая** — проверить `HLDB_PUBLIC_DIR` и наличие
  `public/index.html`.
- **Иконка не находится** — положить SVG/PNG в `public/icons/`.
- **Нужно откатиться** — взять файл из `backups/<timestamp>/` и запустить
  `reinstall.sh`.

## Критерии успешной автоматической установки

- `readme.md`, `hldb/` и `public/` находятся в каталоге установки.
- `systemctl is-active <HLDB_SERVICE_NAME>.service` возвращает `active`
  (если systemd есть).
- `http://<IP-сервера>:<HLDB_PORT>/api/health` возвращает
  `{"status":"ok",...}`.
- `/api/settings`, `/api/theme-template`, `/api/backgrounds` отвечают 200,
  фон по умолчанию — `assets/images/background.jpg`.
- Главная страница отдаётся с кодом 200 без nginx.
- Используется один файл `config/variables.env`, код приложения не изменялся.
