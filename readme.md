# hldb

![Панель hldb](screenshot.png)

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue)
![License MIT](https://img.shields.io/badge/license-MIT-green)
![No dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![Docker image](https://img.shields.io/badge/Docker-Alpine%20~18%20MB-blueviolet)

**hldb** — автономная панель локальных сервисов: компактный дашборд со ссылками
на домашние сервисы, индикаторами HTTP/PING и настройкой внешнего вида прямо в
браузере.

Приложение полностью самодостаточно: оно одновременно отдаёт фронтенд и
обрабатывает API, написано на стандартной библиотеке Python 3 и не требует
nginx, Apache, curl, `/usr/bin/ping`, Node.js, базы данных или pip-пакетов.
Работает как в Docker, так и на чистой Linux-системе через `install.sh` или
`run.sh`.

Интерфейс локализован на русский и английский. Новый язык добавляется файлом
в `public/assets/js/i18n/locales` и регистрацией в
`public/assets/js/i18n/index.js` — без изменения логики приложения. Подробная
инструкция: [Добавление нового языка](#добавление-нового-языка).

> Все адреса, пользователи и пароли в документации — примеры. В примерах
> используются `192.0.2.x`, `admin` и `change-me`. Замените их на свои.

## Содержание

- [Возможности](#возможности)
- [Требования](#требования)
- [Быстрый старт](#быстрый-старт)
- [Конфигурация](#конфигурация)
- [Запуск в Docker](#запуск-в-docker)
- [Установка без Docker](#установка-без-docker)
- [Структура проекта](#структура-проекта)
- [Данные и настройки](#данные-и-настройки)
  - [Добавление нового языка](#добавление-нового-языка)
- [API](#api)
- [Как это работает](#как-это-работает)
- [Разработка](#разработка)
- [Устранение неполадок](#устранение-неполадок)
- [Удаление](#удаление)
- [Безопасность](#безопасность)
- [Вклад в проект](#вклад-в-проект)
- [Лицензия](#лицензия)
- [Публикация на GitHub](#публикация-на-github)
- [Публикация Docker-образа](#публикация-docker-образа)
- [Об участии ИИ](#об-участии-ии)

## Возможности

- Плитки со ссылками на внутренние сервисы и адаптивная тёмная тема.
- Два независимых индикатора на каждой плитке: `HTTP` (из браузера) и `PING`
  (с сервера).
- ICMP-пинг на чистом Python через RAW-сокет, без вызова `ping`.
- Добавление, редактирование и удаление сервисов прямо в браузере через API.
  Удаление требует подтверждения в фирменном диалоге, чтобы не убрать сервис
  случайно.
- Поиск сервисов по названию, описанию, адресу, хосту и URL: кнопка поиска
  рядом с проверкой доступности, результаты фильтруются по мере ввода.
- Категории сервисов: предустановленный список (медиа, сеть, безопасность,
  инфраструктура, виртуализация и другие), выбор при добавлении и
  редактировании, автоматическая группировка карточек по категориям.
- Календарная лента в верхней части страницы: даты идут в ряд в формате
  «день недели число месяц», текущая дата выделена лёгким акцентом, соседние
  дни видны, а края ленты плавно размываются и растворяются в фоне. При
  наступлении новой даты лента прокручивается.
- Клик по текущей дате открывает полноэкранный календарь на месяц в фирменном
  модальном окне: сетка недель с учётом первого дня недели выбранного языка,
  переход между месяцами, кнопка «Сегодня» и подробная информация о выбранном
  дне — неделя по ISO, день года, число дней в месяце и сколько дней осталось.
  Календарь управляется стрелками, клавишами `PageUp`/`PageDown` и закрывается
  по `Esc` или клику по фону.
- Настройки внешнего вида: вкладки «Общее», «Язык», «Фон» и «Цвета»,
  показ заголовка и подзаголовка (по умолчанию скрыты), интервал обновления,
  выбор фона, сила размытия фона, источник иконок и редактируемые цвета.
- Загрузка собственного фона (JPG, PNG или WebP) прямо из вкладки «Фон»;
  изображение проверяется по сигнатуре, сохраняется под безопасным именем и
  сразу появляется в списке фонов.
- Кнопка «Сбросить всё» в настройках возвращает все настройки приложения к
  значениям по умолчанию после подтверждения; список сервисов не меняется.
- Переключение языка интерфейса (русский/английский) во вкладке «Язык».
  Переводы интерфейса лежат в `public/assets/js/i18n/locales`, серверные
  сообщения — в `hldb/i18n.py`. Новый язык добавляется копированием файла
  локали и одной строкой регистрации в `public/assets/js/i18n/index.js`;
  логика приложения не меняется. Пошаговая инструкция — в разделе
  [Добавление нового языка](#добавление-нового-языка).
- Создание цветовой схемы из цветовой гаммы выбранного фона через Canvas API —
  без серверных библиотек работы с изображениями.
- Настройки приложения хранятся отдельно от списка сервисов — в
  `data/settings.json`.
- Шаблон цветовой схемы `config/theme.template.json` задаёт редактируемые поля
  и значения по умолчанию. Тема и фон по умолчанию не меняются.
- Атомарная запись `data/services.json` и `data/settings.json`: временный файл
  и `os.replace`.
- Локальные иконки в `public/icons/` и безопасная загрузка новых иконок из
  настраиваемого источника; по умолчанию — `dashboard-icons` на GitHub.
- Встроенный HTTP-сервер на `http.server.ThreadingHTTPServer`.
- Логирование в `logs/hldb.log` и stdout.
- Резервные копии настроек, данных, иконок и загруженных фонов при каждой
  повторной установке.
- Идемпотентный `install.sh`: повторный запуск не теряет данные.
- Компактный Docker-образ на `python:3.13-alpine` без pip-зависимостей.

## Требования

- Linux с Python **3.10+** (Debian 12/13, Ubuntu 22.04+ и другие).
- Для порта ниже 1024 нужен `root` или `CAP_NET_BIND_SERVICE`.
- Для ICMP нужен `root` или `CAP_NET_RAW`.
- systemd — необязательно, только для автозапуска.
- Docker и Docker Compose — необязательно, только для контейнерного запуска.

Зависимостей для установки нет: не нужны nginx, curl, ping, pip-пакеты и
системные репозитории.

## Быстрый старт

### Docker

```bash
git clone <URL-репозитория> hldb
cd hldb
docker compose up -d --build
docker compose ps
```

Панель будет доступна по адресу `http://<IP-сервера>/`. Подробнее —
[Запуск в Docker](#запуск-в-docker).

### Без Docker

```bash
git clone <URL-репозитория> hldb
cd hldb
sudo ./install.sh
```

Скрипт установит проект в `/opt/hldb`, создаст systemd-сервис (если доступен)
и проверит API. Подробнее — [Установка без Docker](#установка-без-docker).

## Конфигурация

Все параметры приложения вынесены в один файл — **`config/variables.env`**.
Каталог установки, имя systemd-сервиса, пользователь, порт, пути и лимиты
меняются там, без правки кода. `install.sh` читает этот же файл. Параметры
Docker Compose (внешний порт и тег образа) задаются в `.env`.

```dotenv
# Установка
HLDB_INSTALL_DIR=/opt/hldb
HLDB_SERVICE_NAME=hldb
HLDB_SERVICE_USER=root
HLDB_SERVICE_GROUP=root
HLDB_PYTHON=/usr/bin/python3

# HTTP
HLDB_HOST=0.0.0.0
HLDB_PORT=80

# Пути
HLDB_PUBLIC_DIR=public
HLDB_SERVICES_PATH=data/services.json
HLDB_SETTINGS_PATH=data/settings.json
HLDB_THEME_TEMPLATE_PATH=config/theme.template.json
HLDB_BACKGROUNDS_DIR=public/assets/images
HLDB_ICONS_DIR=public/icons

# Иконки и лимиты
HLDB_ICON_REPO=https://raw.githubusercontent.com/homarr-labs/dashboard-icons/main
HLDB_ICON_TIMEOUT=5
HLDB_MAX_ICON_SIZE=2000000
HLDB_MAX_BODY_SIZE=16384
HLDB_MAX_BACKGROUND_SIZE=10485760
HLDB_PING_TIMEOUT=2.5
```

| Переменная | По умолчанию | Назначение |
|------------|--------------|------------|
| `HLDB_INSTALL_DIR` | `/opt/hldb` | каталог установки и данных |
| `HLDB_SERVICE_NAME` | `hldb` | имя systemd-сервиса |
| `HLDB_SERVICE_USER` | `root` | пользователь сервиса |
| `HLDB_SERVICE_GROUP` | `root` | группа сервиса |
| `HLDB_PYTHON` | `/usr/bin/python3` | интерпретатор Python 3.10+ |
| `HLDB_HOST` | `0.0.0.0` | адрес слушания |
| `HLDB_PORT` | `80` | порт HTTP-сервера |
| `HLDB_PUBLIC_DIR` | `public` | каталог статики |
| `HLDB_SERVICES_PATH` | `data/services.json` | файл со списком сервисов |
| `HLDB_SETTINGS_PATH` | `data/settings.json` | файл настроек приложения |
| `HLDB_THEME_TEMPLATE_PATH` | `config/theme.template.json` | шаблон цветовой схемы |
| `HLDB_BACKGROUNDS_DIR` | `public/assets/images` | каталог доступных фонов |
| `HLDB_ICONS_DIR` | `public/icons` | каталог локальных иконок |
| `HLDB_ICON_REPO` | `.../dashboard-icons/main` | источник иконок по умолчанию; меняется в настройках |
| `HLDB_ICON_TIMEOUT` | `5` | таймаут загрузки иконки, сек |
| `HLDB_MAX_ICON_SIZE` | `2000000` | максимальный размер иконки, байт |
| `HLDB_MAX_BODY_SIZE` | `16384` | максимальный размер JSON-запроса, байт |
| `HLDB_MAX_BACKGROUND_SIZE` | `10485760` | максимальный размер загружаемого фона, байт (10 МБ) |
| `HLDB_PING_TIMEOUT` | `2.5` | таймаут ICMP-проверки, сек |

Относительные пути считаются от каталога установки. Переменные окружения с
теми же именами имеют приоритет над файлом. `HLDB_CONFIG` позволяет приложению
прочитать другой файл конфигурации, `HLDB_DEST` — устаревший синоним каталога
установки, поддерживается для совместимости.

Для Docker есть отдельные переменные, которые читает Compose, а не приложение:

- `HLDB_HTTP_PORT` — внешний порт контейнера;
- `HLDB_IMAGE_REPO` и `HLDB_IMAGE_TAG` — репозиторий и тег готового образа
  для `docker-compose.hub.yml`.

Они не входят в `config/variables.env`, потому что Docker Compose не использует
`env_file` для подстановки `${...}`. Шаблон лежит в `.env.example`, локальный
файл `.env` в git не попадает.

### Перенос на другой компьютер

1. Скопируйте каталог проекта на новую машину.
2. Отредактируйте `config/variables.env`: каталог, порт, пользователя и пути.
   Для Docker при необходимости создайте `.env` из `.env.example`.
3. Запустите `sudo ./install.sh` или `docker compose up -d --build`.

Код и фронтенд менять не нужно. Если порт ниже 1024 или нужен ICMP, запускайте
сервис от пользователя с нужными правами (`HLDB_SERVICE_USER`).

## Запуск в Docker

Docker — необязательный способ запуска. Установка на чистую систему без Docker
продолжает работать без изменений.

В проекте есть:

- `Dockerfile` — образ на `python:3.13-alpine`, без pip-пакетов и лишних файлов;
- `.dockerignore` — не включает в образ тесты, документацию, bare-metal скрипты,
  логи и данные;
- `docker-compose.yml` — публикация порта, volume-каталоги, healthcheck и
  capabilities для ICMP;
- `docker-compose.hub.yml` — то же самое для готового образа из Docker Hub.
- `docker-entrypoint.sh` — создаёт недостающие каталоги и начальные
  `data/services.json` / `data/settings.json`.

### Запуск

```bash
cd hldb
cp .env.example .env      # при необходимости измените HLDB_HTTP_PORT
docker compose up -d --build
docker compose ps
```

Открыть панель:

```text
http://<IP-сервера>/
```

Например, для условного сервера из примеров — `http://192.0.2.10/`.

Полезные команды:

```bash
docker compose logs -f hldb     # логи
docker compose restart hldb     # перезапуск
docker compose down             # остановка, данные сохраняются
docker compose build --pull     # пересобрать образ
docker compose up -d            # применить обновление
```

### Готовый образ из Docker Hub

Если локальная сборка не нужна, используйте `docker-compose.hub.yml`. Он
запускает опубликованный образ `artyvr/hldb`:

```bash
cp .env.example .env
docker compose -f docker-compose.hub.yml pull
docker compose -f docker-compose.hub.yml up -d
```

По умолчанию берётся `artyvr/hldb:latest`. Чтобы закрепить версию, задайте тег
в `.env` или в команде:

```bash
HLDB_IMAGE_TAG=3.0.0 docker compose -f docker-compose.hub.yml up -d
```

Данные, логи и резервные копии остаются в `./data`, `./logs`, `./backups`.
Пользовательские иконки и фоны хранятся в именованных томах `hldb-icons` и
`hldb-backgrounds`; при первом запуске в них копируются стандартные файлы из
образа. Для доступа к этим файлам с хоста замените тома на bind-mount, как
показано комментарием в compose-файле.

### Переменные и порты

Контейнер читает `config/variables.env` через `env_file`. Внутри контейнера
приложение слушает порт `80`; наружу порт задаётся переменной
`HLDB_HTTP_PORT`:

```bash
HLDB_HTTP_PORT=8080 docker compose up -d
```

или создайте `.env` рядом с `docker-compose.yml` по шаблону `.env.example`:

```bash
cp .env.example .env
```

```dotenv
HLDB_HTTP_PORT=8080
```

Остальные параметры (`HLDB_ICON_REPO`, таймауты, лимиты, пути) берутся из
`config/variables.env`. Значение `HLDB_PORT` внутри контейнера принудительно
равно `80`, чтобы совпадать с `EXPOSE` и healthcheck.

### Данные и обновление

Снаружи сохраняются:

- `./data` — список сервисов и настройки;
- `./logs` — логи;
- `./backups` — резервные копии;
- `./public/icons` — иконки;
- `./public/assets/images` — фоны, включая загруженные через интерфейс.

При первом запуске пустые каталоги заполняются примерами. Обновление образа не
удаляет эти каталоги. Полное удаление данных — только вручную после остановки
контейнера.

### ICMP в контейнере

Для `PING` контейнеру нужен `CAP_NET_RAW`, он уже добавлен в
`docker-compose.yml`. Порт `80` требует `CAP_NET_BIND_SERVICE`; он также указан
явно. Если меняете пользователя контейнера, проверьте права на volume-каталоги.

## Установка без Docker

Пример условных данных для команд ниже: сервер `192.0.2.10`, пользователь
`admin`, пароль `change-me`. Это пример, а не реальные адрес и пароль —
замените их на свои.

### 1. Копирование проекта

```bash
scp -r ./hldb admin@192.0.2.10:/tmp/hldb
ssh admin@192.0.2.10
```

### 2. Настройка переменных

```bash
nano /tmp/hldb/config/variables.env
```

Проверьте каталог установки, порт, пользователя, группу и интерпретатор Python.

### 3. Установка

```bash
sudo /tmp/hldb/install.sh
```

Скрипт скопирует проект в `HLDB_INSTALL_DIR` (по умолчанию `/opt/hldb`).

### 4. Открытие панели

```text
http://192.0.2.10/
```

Адрес и порт задаются переменными `HLDB_HOST` и `HLDB_PORT`.

### Повторная установка из каталога проекта

```bash
cd /opt/hldb
sudo ./reinstall.sh
```

`install.sh` (и `reinstall.sh`) делает следующее:

1. Читает `config/variables.env` и переменные окружения.
2. Проверяет версию Python.
3. Останавливает текущий экземпляр сервиса или процесс из `run/hldb.pid`.
4. Создаёт резервную копию `config/variables.env`,
   `config/theme.template.json`, `data/services.json`, `data/settings.json`
   и `public/icons/` в `backups/<дата-время>/`.
5. Копирует файлы проекта в `HLDB_INSTALL_DIR`, сохраняя пользовательские
   версии конфигурации, шаблона темы, данных и иконок. Служебные каталоги
   `.git`, `.github` и кэши Python не копируются.
6. Создаёт недостающие каталоги и файлы по умолчанию, включая
   `data/settings.json`.
7. Генерирует systemd-юнит из `deploy/hldb.service.in` под текущий каталог,
   пользователя и интерпретатор Python.
8. Устанавливает права: каталоги `755`, файлы `644`, скрипты `755`,
   `data/services.json` и `data/settings.json` — `664`.
9. Регистрирует и запускает сервис, если systemd доступен. Без systemd
   запускает `run.sh` в фоне и пишет PID.
10. Проверяет `GET /api/health`, `/api/services`, `/api/settings`,
    `/api/theme-template`, `/api/backgrounds`, `/api/icons` и главную страницу
    через `urllib.request` — без `curl`.

Повторный запуск безопасен: пользовательские данные не перезаписываются.

### Ручной запуск без установки

Если нужен запуск прямо из каталога проекта:

```bash
cp config/services.example.json data/services.json
./run.sh
```

`data/settings.json` создастся автоматически при первом чтении настроек.
Остановка — `Ctrl+C`.

Если приложение запущено через systemd:

```bash
systemctl stop hldb.service
systemctl status hldb.service
```

Имя сервиса задаётся в `HLDB_SERVICE_NAME`; если вы его изменили, используйте
своё имя вместо `hldb`.

## Структура проекта

```text
hldb/
├── hldb/                       # Python-пакет приложения
│   ├── __init__.py             # версия
│   ├── __main__.py             # точка входа: python3 -m hldb
│   ├── api.py                  # бизнес-логика API
│   ├── app_settings.py         # data/settings.json, миграция и валидация
│   ├── config.py               # чтение config/variables.env
│   ├── http_server.py          # статические файлы и маршруты /api/*
│   ├── i18n.py                 # серверные переводы и Accept-Language
│   ├── icons.py                # поиск, проверка и скачивание иконок
│   ├── icmp.py                 # ICMP echo на RAW-сокете
│   ├── storage.py              # чтение и атомарная запись services.json
│   └── validation.py           # валидация записи сервиса
├── config/
│   ├── variables.env           # единый файл переменных
│   ├── services.example.json   # пример списка сервисов
│   └── theme.template.json     # шаблон редактируемой цветовой схемы
├── data/                       # runtime-данные, в git не коммитятся
│   ├── services.json           # текущий список сервисов
│   └── settings.json           # заголовок, видимость, иконки, фон и тема
├── public/                     # корень статического сайта
│   ├── index.html
│   ├── favicon.png
│   ├── icons/                  # локальные иконки
│   └── assets/
│       ├── css/                # tokens, base, layout, components, animations, responsive
│       ├── images/             # background.jpg (по умолчанию) и дополнительные фоны
│       └── js/                 # ES-модули: api, theme, state, i18n, ui/*, utils/*
├── deploy/
│   └── hldb.service.in         # шаблон systemd-юнита
├── tests/                      # unittest
├── .github/workflows/
│   ├── ci.yml                  # тесты и сборка Docker в GitHub Actions
│   └── docker-publish.yml      # публикация multi-arch образа в Docker Hub
├── Dockerfile                  # компактный образ Python 3 + Alpine
├── .dockerignore               # исключения из контекста сборки
├── .env.example                # шаблон настроек Docker Compose
├── docker-compose.yml          # запуск в Docker (локальная сборка)
├── docker-compose.hub.yml      # запуск готового образа artyvr/hldb
├── docker-entrypoint.sh        # инициализация данных в контейнере
├── install.sh                  # основная установка/переустановка
├── reinstall.sh                # обёртка для ручной переустановки
├── run.sh                      # прямой запуск приложения
├── logs/                       # hldb.log, stdout.log
├── run/                        # hldb.pid при запуске без systemd
├── backups/                    # резервные копии по датам
├── ai-install.md               # инструкция для нейросетей/агентов
├── CONTRIBUTING.md
├── SECURITY.md
├── LICENSE
├── pyproject.toml
├── .editorconfig
├── .gitattributes
├── .gitignore
└── readme.md                   # этот файл
```

## Данные и настройки

### services.json

`data/services.json` содержит только список сервисов:

```json
{
  "services": [
    {
      "name": "Demo web service",
      "description": "Тестовый сервис — замените на свой",
      "category": "web",
      "host": "192.0.2.10",
      "port": 8080,
      "scheme": "http",
      "path": "/",
      "icon": "icons/nginx.svg"
    }
  ]
}
```

В дистрибутиве уже есть один тестовый сервис: он нужен только для
наглядности и заменяется через интерфейс панели.

Поле `category` задаёт группу карточки на странице. В интерфейсе доступен
предустановленный список категорий: медиа, сеть, безопасность,
инфраструктура, виртуализация, контейнеры, хранилище, резервное копирование,
мониторинг, базы данных, веб, разработка, автоматизация, связь,
продуктивность, умный дом, игры, загрузки, облако и прочее. Если поле не
указано, сервис попадает в группу «Прочее». Группы выводятся в порядке
списка, карточки внутри группы сохраняют исходный порядок `services.json`.

Поддерживаются дополнительные поля `url` и `checkUrl` — они сохраняются при
редактировании, если хост не менялся. Старые поля `title`, `subtitle` и
`refreshInterval` автоматически переносятся в `data/settings.json` при первом
чтении настроек.

Файл создаётся автоматически из `config/services.example.json` при установке,
запуске в Docker или первом обращении, если его нет. В git он не коммитится:
это пользовательские данные.

### settings.json

Настройки приложения хранятся отдельно от списка сервисов:

```json
{
  "title": "Локальные сервисы",
  "subtitle": "Панель доступа к сервисам домашней сети",
  "showHeading": false,
  "refreshInterval": 60,
  "language": "ru",
  "iconRepo": "https://raw.githubusercontent.com/homarr-labs/dashboard-icons/main",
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
    "checking": "#e2c1b8"
  }
}
```

`showHeading` по умолчанию равно `false`: заголовок и подзаголовок не выводятся
на странице, но остаются в настройках и в названии вкладки браузера. Включить
их показ можно флажком в разделе «Общее». `iconRepo` задаёт источник иконок:
если поле не менять, используется значение `HLDB_ICON_REPO` из
`config/variables.env`.

`backgroundBlur` задаёт силу размытия фонового изображения в пикселях и
регулируется ползунком на вкладке «Фон». Допустимый диапазон — от 0 до 40,
значение по умолчанию — 14. При 0 размытие отключается.

`language` задаёт язык интерфейса: `ru` или `en` по умолчанию `ru`. Значение
меняется во вкладке «Язык» и сохраняется вместе с остальными настройками.
Сервер принимает любой код вида `ru`, `en` или `en-US`; если для языка нет
словаря, интерфейс откатывается к русскому. Заголовок и подзаголовок по
умолчанию переводятся автоматически, а пользовательские значения остаются
как есть.

Интервал обновления ограничен снизу 15 секундами. Цвета сохраняются в hex,
а полупрозрачные и производные оттенки вычисляются в браузере (`theme.js`).
Кнопка «Сбросить схему» возвращает только цвета и фон и работает как
предпросмотр до нажатия «Сохранить». Кнопка «Сбросить всё» после подтверждения
сразу записывает в `data/settings.json` значения по умолчанию для всех настроек
приложения (заголовок, язык, фон, размытие, источник иконок и цвета). Список
сервисов в `data/services.json` при этом не изменяется, а загруженные файлы фона
остаются на диске.

### Темы и фоны

`config/theme.template.json` описывает редактируемые поля массива `colors`
(ключ, подпись, значение по умолчанию, подсказка) и объект `defaults`. Можно
добавить или переименовать поля в шаблоне — они появятся в диалоге настроек.
Файл `data/settings.json` можно править и напрямую, не перезапуская сервис:
изменения подхватятся при следующем открытии страницы.

Все файлы из `public/assets/images/` с расширениями `jpg`, `jpeg`, `png`,
`webp` и `svg` автоматически появляются в списке фонов. Фон по умолчанию —
`assets/images/background.jpg`. Во вкладке «Фон» можно загрузить собственное
изображение JPG, PNG или WebP размером до `HLDB_MAX_BACKGROUND_SIZE` (по
умолчанию 10 МБ). Сервер определяет формат по сигнатуре файла, сохраняет его
атомарно под именем `upload-<hash>.<ext>` и возвращает путь для настройки
`background`; SVG и другие форматы через загрузку не принимаются. Загруженные
файлы не коммитятся в git. Кнопка «Создать из фона» анализирует пиксели
изображения через Canvas API в браузере и заполняет цветовую схему; сервер
для этого не декодирует изображения.

### Добавление нового языка

Активный язык хранится в `data/settings.json` (`language`), переключается во
вкладке «Язык» и применяется сразу, без перезагрузки страницы. При изменении
языка перерисовываются карточки, группы категорий, диалоги и сообщения; запросы
к API отправляют заголовок `Accept-Language`, поэтому ошибки сервера также
приходят на выбранном языке. Если перевода для языка нет, интерфейс и сервер
используют русский как запасной.

Порядок добавления нового языка:

1. Создайте `public/assets/js/i18n/locales/<код>.js` со структурой как у
   `ru.js` / `en.js`. В `meta` укажите `htmlLang` (например, `de`), `name`
   (подпись в списке языков, например, `Deutsch`), `locale` (например,
   `de-DE`) и `description`. Остальные ключи должны повторять структуру
   существующей локали.
2. Импортируйте словарь в `public/assets/js/i18n/index.js` и добавьте его в
   объект `LOCALES`. Список `AVAILABLE_LANGUAGES` и выпадающий список во
   вкладке «Язык» строятся автоматически, менять HTML не нужно.
3. При необходимости добавьте серверные сообщения в словарь `MESSAGES` в
   `hldb/i18n.py` под тем же кодом языка. Без серверного словаря интерфейс
   будет работать, а сообщения API останутся на русском.
4. Проверьте результат: `python3 -m unittest discover -s tests -q`, затем
   откройте настройки, выберите новый язык и убедитесь, что перерисовываются
   карточки, категории, диалоги и сообщения.

Минимальный пример файла локали:

```js
export default {
  meta: {
    htmlLang: 'de',
    name: 'Deutsch',
    locale: 'de-DE',
    description: 'HLDB — lokale Dienstübersicht',
  },
  // ... остальные разделы и ключи как в ru.js / en.js
};
```

Регистрация в `public/assets/js/i18n/index.js`:

```js
import de from './locales/de.js';

const LOCALES = Object.freeze({ ru, en, de });
```

Код языка в `data/settings.json` может быть вида `de` или `de-DE`; значение
нормализуется, а при отсутствии перевода используется `ru`.

### Иконки

- Текущие иконки лежат в `public/icons/` и отдаются по `/icons/<имя>`.
- Если указанной иконки нет, сервер ищет её по имени сервиса в источнике из
  настроек. По умолчанию это `homarr-labs/dashboard-icons`.
- Источник можно изменить в разделе «Общее» → «Источник иконок»: укажите
  базовый URL репозитория или шаблон с `{name}`, `{ext}` и `{folder}`.
  Для базового URL проверяется `<repo>/svg|png/<имя>`, а для сторонних
  источников — также `<repo>/<имя>`.
- По прямой ссылке иконку можно скачать только с хоста настроенного источника
  и с `github.com` / `raw.githubusercontent.com`.
- Максимальный размер — 2 МБ; проверяется сигнатура `svg`, `png`, `webp`.
- Файл записывается сначала во временный, затем `os.replace`.

Добавить иконку вручную можно просто положив файл в `public/icons/`.

## API

Все ответы — JSON. Ошибки имеют формат `{"error": "сообщение"}` и
локализуются по заголовку `Accept-Language` (`ru` или `en`; по умолчанию
`ru`). Заголовок `Cache-Control: no-store` выставляется для всех API-ответов.

| Метод | Путь | Назначение |
|-------|------|------------|
| `GET` | `/api/health` | состояние сервера |
| `GET` | `/api/ping?host=...` | ICMP-проверка с сервера |
| `GET` | `/api/icons` | список локальных иконок |
| `GET` | `/api/services` | весь `services.json` |
| `GET` | `/api/settings` | текущие настройки приложения |
| `POST` | `/api/settings` | сохранить настройки приложения |
| `POST` | `/api/settings/reset` | вернуть все настройки приложения к значениям по умолчанию |
| `GET` | `/api/theme-template` | шаблон редактируемой цветовой схемы |
| `GET` | `/api/backgrounds` | список доступных фонов, лимит и форматы загрузки |
| `POST` | `/api/backgrounds` | загрузить фон (тело запроса — изображение JPG, PNG или WebP) |
| `POST` | `/api/services` | добавить сервис |
| `PUT` | `/api/services/<index>` | заменить сервис по индексу |
| `DELETE` | `/api/services/<index>` | удалить сервис по индексу |
| `OPTIONS` | любой | `Allow` для кросс-Origin префлайта |

Примеры (адреса условные; `curl` здесь только как клиент, для установки он не
нужен):

```bash
curl http://192.0.2.10/api/health
curl 'http://192.0.2.10/api/ping?host=192.0.2.20'
curl http://192.0.2.10/api/services
curl -X POST -H 'Content-Type: application/json' \
  -d '{"name":"Nextcloud","host":"192.0.2.20","port":443,"scheme":"https","icon":"nextcloud"}' \
  http://192.0.2.10/api/services
curl -X PUT -H 'Content-Type: application/json' \
  -d '{"name":"Nextcloud","host":"192.0.2.20","port":443,"scheme":"https","icon":"icons/nextcloud.svg"}' \
  http://192.0.2.10/api/services/0
curl -X DELETE http://192.0.2.10/api/services/0
```

Ответ `/api/ping`:

```json
{"host": "192.0.2.20", "ok": true, "rtt_ms": 0.412, "error": null}
```

Возможные значения `error`: `invalid host`, `timeout`, `unreachable`,
`no raw socket permission`, `socket error`.

## Как это работает

### HTTP-сервер

Приложение использует `http.server.ThreadingHTTPServer` и отдаёт статику из
`public/` вместе с API. Отдельный веб-сервер не нужен. Статика кешируется
браузером, API отвечает с `Cache-Control: no-store`.

### ICMP без ping

`hldb/icmp.py` самостоятельно:

1. Строит ICMP Echo Request (`type=8`) и считает контрольную сумму RFC 1071.
2. Отправляет пакет через `socket.SOCK_RAW`.
3. Читает сырой IP-пакет, проверяет протокол, идентификатор и номер
   последовательности.
4. Возвращает `ok`, `rtt_ms` и код ошибки.

Для RAW-сокета нужны права root или `CAP_NET_RAW`. Поэтому по умолчанию сервис
запускается от `root`. Внешняя программа `/usr/bin/ping` не используется.

### Логи и бэкапы

- Лог приложения: `logs/hldb.log`.
- При запуске без systemd вывод также попадает в `logs/stdout.log`.
- Резервные копии: `backups/<YYYYmmdd-HHMMSS>/`.
- Для отката достаточно скопировать нужный файл из backup обратно и выполнить
  `./reinstall.sh` или `systemctl restart <имя-сервиса>`.

## Разработка

### Тестирование

```bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q hldb tests
bash -n install.sh reinstall.sh run.sh docker-entrypoint.sh

# Проверка статики
python3 - <<'PY'
from pathlib import Path

for path in Path('public/assets/css').glob('*.css'):
    text = path.read_text(encoding='utf-8')
    assert text.count('{') == text.count('}'), path

html = Path('public/index.html').read_text(encoding='utf-8')
for element in ('tiles', 'toast', 'service-dialog', 'settings-dialog', 'confirm-dialog'):
    assert f'id="{element}"' in html, element
print('static assets OK')
PY
```

### Docker

```bash
docker build -t hldb:dev .
docker run --rm -p 8080:80 hldb:dev
```

### CI

В `.github/workflows/ci.yml` настроены:

- тесты на Python 3.10 и 3.13;
- проверка синтаксиса Python и shell-скриптов;
- проверка статических файлов;
- сборка Docker-образа и smoke-тест `/api/health` и главной страницы.

В `.github/workflows/docker-publish.yml` настроена публикация образа в Docker
Hub по тегам `v*.*.*` и вручную. Подробнее —
[Публикация Docker-образа](#публикация-docker-образа).

### Правила

- Проект использует только стандартную библиотеку Python 3.
- Не добавляйте nginx, curl, pip-пакеты, Node.js и вызов `/usr/bin/ping`.
- Все настройки приложения — в `config/variables.env`; параметры Docker Compose
  (порт и тег образа) — в `.env` (шаблон `.env.example`).
- Пользовательские данные и секреты не коммитятся.
- Подробности — в [CONTRIBUTING.md](CONTRIBUTING.md).

## Устранение неполадок

| Симптом | Причина | Решение |
|---------|---------|---------|
| `Permission denied` на порту ниже 1024 | нет прав | запускать от root или изменить `HLDB_PORT` |
| `no raw socket permission` | нет `CAP_NET_RAW` | запускать от root или выдать capability |
| страница открывается, но API не работает | запрос идёт не через сервер | открывать адрес сервера, а не файл с диска |
| иконка не скачивается | нет доступа к источнику иконок или имя не найдено | проверить источник в настройках или положить файл в `public/icons/` вручную |
| сервис не стартует после обновления | занят порт | остановить старый сервис и повторить `reinstall.sh` |
| неверный порт или путь | значения в другом месте | проверить `config/variables.env` и переменные окружения |
| `data/services.json` отсутствует после клонирования | runtime-файл не хранится в git | скопировать `config/services.example.json` или запустить установку |
| Docker-контейнер не видит изменения порта | переменная не попала в окружение | задать `HLDB_HTTP_PORT` или `.env` рядом с compose-файлом |

## Удаление

```bash
systemctl stop hldb.service
systemctl disable hldb.service
rm -f /etc/systemd/system/hldb.service
systemctl daemon-reload
rm -rf /opt/hldb
```

Если вы изменили `HLDB_SERVICE_NAME` или `HLDB_INSTALL_DIR`, подставьте свои
значения. Для Docker достаточно `docker compose down`, затем удалить каталоги
`data`, `logs`, `backups` и `public/icons` вручную, если они больше не нужны.

## Безопасность

Приложение не содержит встроенной аутентификации. Не публикуйте панель в
открытый интернет без внешней защиты (VPN, reverse proxy с аутентификацией или
межсетевой экран).

Не коммитьте реальные IP-адреса, пароли и ключи. Для сообщений об уязвимостях
используйте [SECURITY.md](SECURITY.md).

## Вклад в проект

Issues и pull request'ы приветствуются. Перед отправкой изменений запустите
тесты и проверьте, что `git status` не содержит runtime-данных, логов и
секретов. Подробнее — [CONTRIBUTING.md](CONTRIBUTING.md).

## Лицензия

Проект распространяется по лицензии MIT. См. [LICENSE](LICENSE).

## Публикация на GitHub

Проект уже подготовлен к публикации: есть `LICENSE`, `SECURITY.md`,
`CONTRIBUTING.md`, `.gitignore` и CI в `.github/workflows/ci.yml`. Создайте
пустой репозиторий на GitHub и отправьте в него исходники:

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/<user>/<repo>.git
git push -u origin main
```

Runtime-данные (`data/`, `logs/`, `backups/`, `dist/`), архивы и локальные
секреты исключены через `.gitignore` и не попадут в репозиторий.

## Публикация Docker-образа

Образ публикуется workflow `.github/workflows/docker-publish.yml` в Docker Hub
под именем `<DOCKERHUB_USERNAME>/hldb`. Репозиторий `hldb` должен существовать
в Docker Hub (или создаётся при первом push). Например, при логине `artyvr`
образ называется `artyvr/hldb`; его запуск описан в
[готовом образе из Docker Hub](#готовый-образ-из-docker-hub).

Перед первым запуском добавьте в GitHub → **Settings → Secrets and variables →
Actions**:

| Тип | Имя | Назначение |
|-----|-----|------------|
| Variable | `DOCKERHUB_USERNAME` | логин Docker Hub |
| Secret | `DOCKERHUB_TOKEN` | access token Docker Hub (не пароль) |

Токен создаётся в Docker Hub → **Account settings → Security → New access
token** с правами чтения и записи.

Публикация запускается:

- автоматически при push тега вида `v3.0.0`;
- вручную: **Actions → Publish Docker image → Run workflow** (можно указать
  дополнительный тег).

Workflow сначала прогоняет тесты, затем собирает образ для `linux/amd64` и
`linux/arm64`, публикует теги версии (`3.0.0`, `3.0`, `3`), `sha-<commit>` и
`latest` для стабильных тегов. Используются кэш GitHub Actions, provenance и
SBOM. Секреты не хранятся в репозитории.

Пример выпуска версии:

```bash
git tag v3.0.0
git push origin v3.0.0
```

## Об участии ИИ

Проект создавался с помощью нейросетей: ИИ помогал с кодом, интерфейсом,
тестами и документацией. Все изменения проверяются автоматическими тестами и
вручную, а решения и ответственность остаются за сопровождающими проекта.

## См. также

- [ai-install.md](ai-install.md) — инструкция для автоматической установки
  нейросетью или агентом.
- [CONTRIBUTING.md](CONTRIBUTING.md) — правила разработки.
- [SECURITY.md](SECURITY.md) — политика безопасности.
