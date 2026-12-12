"""Локализация серверных сообщений.

Язык запроса определяется из заголовка ``Accept-Language`` и хранится в
``contextvars``: каждый поток-обработчик устанавливает своё значение, поэтому
общий экземпляр ``Api`` безопасно использовать из ThreadingHTTPServer.

Чтобы добавить новый язык, достаточно добавить его словарь в ``MESSAGES``.
Если для языка нет перевода, используется ``DEFAULT_LANGUAGE``.
"""

from __future__ import annotations

import re
from contextvars import ContextVar
from typing import Any, Dict

DEFAULT_LANGUAGE = "ru"
LANGUAGE_RE = re.compile(r"^[a-z]{2}(?:[-_][a-z]{2})?$")

MESSAGES: Dict[str, Dict[str, str]] = {
    "ru": {
        "errors.required_json": "Ожидается JSON-объект",
        "errors.invalid_host": "Некорректный IP-адрес или имя хоста",
        "errors.name_host_required": "Укажите название и адрес",
        "errors.invalid_port": "Некорректный порт",
        "errors.port_range": "Порт должен быть от 1 до 65535",
        "errors.services_format": "services.json имеет неожиданный формат",
        "errors.service_not_found": "Сервис с таким номером не найден",
        "errors.read_services": "Не удалось прочитать services.json: {error}",
        "errors.read_settings": "Не удалось прочитать настройки: {error}",
        "errors.write_settings": "Не удалось записать настройки: {error}",
        "errors.write_services": "Не удалось записать services.json: {error}",
        "errors.settings_object": "Ожидается JSON-объект настроек",
        "errors.icon_repo_required": "Укажите источник иконок",
        "errors.icon_repo_too_long": "Слишком длинный адрес источника иконок",
        "errors.icon_repo_spaces": "Адрес источника иконок не должен содержать пробелы",
        "errors.icon_repo_http": "Источник иконок должен быть http(s)-адресом",
        "errors.icon_repo_credentials": "Источник иконок не должен содержать логин и пароль",
        "errors.icon_repo_query": "Источник иконок не должен содержать параметры или якорь",
        "errors.background_path": "Некорректный путь фона",
        "errors.background_missing": "Файл фона не найден",
        "errors.background_empty": "Пустой файл изображения",
        "errors.background_type": "Поддерживаются только изображения JPG, PNG и WebP",
        "errors.background_too_large": "Файл изображения слишком большой",
        "errors.write_background": "Не удалось сохранить фон: {error}",
        "errors.theme_object": "theme должен быть объектом",
        "errors.color_invalid": "Некорректный цвет для «{key}»",
        "errors.icon_path": "Некорректный путь иконки",
        "errors.icon_missing": "Не удалось найти или скачать иконку для сервиса",
        "errors.icon_url_source": "Иконку по URL можно скачать только с разрешённого источника",
        "errors.icon_filename": "Некорректное имя файла иконки",
        "errors.icon_download": "Не удалось скачать иконку по указанному URL",
        "errors.not_found": "Не найдено",
        "errors.internal": "Внутренняя ошибка сервера",
        "errors.route_not_found": "Маршрут не найден",
        "errors.content_length": "Некорректный Content-Length",
        "errors.empty_body": "Пустой запрос",
        "errors.body_too_large": "Слишком большой запрос",
        "errors.incomplete_body": "Запрос получен не полностью",
        "errors.invalid_json": "Некорректный JSON",
        "errors.forbidden": "Доступ запрещён",
        "errors.file_not_found": "Файл не найден",
    },
    "en": {
        "errors.required_json": "Expected a JSON object",
        "errors.invalid_host": "Invalid IP address or hostname",
        "errors.name_host_required": "Enter a name and address",
        "errors.invalid_port": "Invalid port",
        "errors.port_range": "Port must be between 1 and 65535",
        "errors.services_format": "services.json has an unexpected format",
        "errors.service_not_found": "Service with this number was not found",
        "errors.read_services": "Failed to read services.json: {error}",
        "errors.read_settings": "Failed to read settings: {error}",
        "errors.write_settings": "Failed to save settings: {error}",
        "errors.write_services": "Failed to save services.json: {error}",
        "errors.settings_object": "Expected a settings JSON object",
        "errors.icon_repo_required": "Specify an icon source",
        "errors.icon_repo_too_long": "Icon source URL is too long",
        "errors.icon_repo_spaces": "Icon source URL must not contain spaces",
        "errors.icon_repo_http": "Icon source must be an http(s) URL",
        "errors.icon_repo_credentials": "Icon source must not contain a username or password",
        "errors.icon_repo_query": "Icon source must not contain a query or fragment",
        "errors.background_path": "Invalid background path",
        "errors.background_missing": "Background file not found",
        "errors.background_empty": "The image file is empty",
        "errors.background_type": "Only JPG, PNG and WebP images are supported",
        "errors.background_too_large": "The image file is too large",
        "errors.write_background": "Failed to save the background: {error}",
        "errors.theme_object": "theme must be an object",
        "errors.color_invalid": "Invalid color for \"{key}\"",
        "errors.icon_path": "Invalid icon path",
        "errors.icon_missing": "Could not find or download an icon for the service",
        "errors.icon_url_source": "Icons can only be downloaded from an allowed source URL",
        "errors.icon_filename": "Invalid icon filename",
        "errors.icon_download": "Could not download the icon from the specified URL",
        "errors.not_found": "Not found",
        "errors.internal": "Internal server error",
        "errors.route_not_found": "Route not found",
        "errors.content_length": "Invalid Content-Length",
        "errors.empty_body": "Empty request",
        "errors.body_too_large": "Request is too large",
        "errors.incomplete_body": "The request was not received completely",
        "errors.invalid_json": "Invalid JSON",
        "errors.forbidden": "Access denied",
        "errors.file_not_found": "File not found",
    },
}

_language: ContextVar[str] = ContextVar("hldb_language", default=DEFAULT_LANGUAGE)


def clean_language(value: Any) -> str:
    """Нормализует код языка для хранения в настройках."""
    code = str(value or "").strip().lower().replace("_", "-")
    return code if LANGUAGE_RE.fullmatch(code) else DEFAULT_LANGUAGE


def normalize_language(value: Any) -> str:
    """Возвращает язык, для которого есть серверный словарь."""
    code = clean_language(value)
    if code in MESSAGES:
        return code
    base = code.split("-")[0]
    return base if base in MESSAGES else DEFAULT_LANGUAGE


def language_from_header(value: Any) -> str:
    """Выбирает первый поддерживаемый язык из заголовка Accept-Language."""
    for part in str(value or "").split(","):
        code = clean_language(part.split(";")[0].strip())
        if code in MESSAGES:
            return code
        base = code.split("-")[0]
        if base in MESSAGES:
            return base
    return DEFAULT_LANGUAGE


def set_request_language(value: Any) -> str:
    language = normalize_language(value)
    _language.set(language)
    return language


def get_request_language() -> str:
    return _language.get()


def translate(language: Any, message_key: str, **params: Any) -> str:
    catalog = MESSAGES.get(normalize_language(language)) or MESSAGES[DEFAULT_LANGUAGE]
    template = catalog.get(message_key) or MESSAGES[DEFAULT_LANGUAGE].get(message_key) or message_key
    if not params:
        return template
    try:
        return template.format(**params)
    except (KeyError, ValueError):
        return template


def tr(message_key: str, **params: Any) -> str:
    """Переводит сообщение на язык текущего запроса."""
    return translate(get_request_language(), message_key, **params)
