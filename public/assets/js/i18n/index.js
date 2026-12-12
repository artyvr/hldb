import ru from './locales/ru.js';
import en from './locales/en.js';

/*
 * Реестр языков. Чтобы добавить новый язык:
 *   1. создайте public/assets/js/i18n/locales/<код>.js с такой же структурой;
 *   2. импортируйте словарь выше и добавьте его в LOCALES;
 *   3. при необходимости добавьте серверные сообщения в hldb/i18n.py.
 * Язык хранится в data/settings.json и приходит в поле language.
 */
const LOCALES = Object.freeze({ ru, en });

export const FALLBACK_LANGUAGE = 'ru';

export const AVAILABLE_LANGUAGES = Object.freeze(
  Object.keys(LOCALES).map((code) => Object.freeze({
    code,
    name: LOCALES[code].meta.name,
    locale: LOCALES[code].meta.locale,
  })),
);

let current = FALLBACK_LANGUAGE;

function lookup(locale, key) {
  return String(key)
    .split('.')
    .reduce((node, part) => (
      node && typeof node === 'object' ? node[part] : undefined
    ), locale);
}

function format(template, params) {
  if (!params) return template;
  return template.replace(/\{(\w+)\}/g, (match, name) => (
    Object.prototype.hasOwnProperty.call(params, name)
      ? String(params[name])
      : match
  ));
}

export function normalizeLanguage(value) {
  const code = String(value || '').trim().toLowerCase().replace(/_/g, '-');
  if (LOCALES[code]) return code;
  const base = code.split('-')[0];
  return LOCALES[base] ? base : FALLBACK_LANGUAGE;
}

export function getLanguage() {
  return current;
}

export function getLocaleCode() {
  return LOCALES[current].meta.locale;
}

export function setLanguage(value) {
  current = normalizeLanguage(value);
  document.documentElement.lang = LOCALES[current].meta.htmlLang;
  return current;
}

export function t(key, params) {
  let value = lookup(LOCALES[current], key);
  if (typeof value !== 'string') {
    value = lookup(LOCALES[FALLBACK_LANGUAGE], key);
  }
  return typeof value === 'string' ? format(value, params) : String(key);
}

export function defaultVariants(key) {
  return Object.values(LOCALES)
    .map((locale) => lookup(locale, key))
    .filter((value) => typeof value === 'string');
}

/**
 * Если значение совпадает с одним из встроенных переводов, показывает
 * перевод для текущего языка. Пользовательские значения не меняются.
 */
export function localizeValue(value, key) {
  const text = String(value || '').trim();
  if (!text) return t(key);
  return defaultVariants(key).includes(text) ? t(key) : value;
}

export function applyTranslations(root = document) {
  if (!root || !root.querySelectorAll) return;

  root.querySelectorAll('[data-i18n]').forEach((element) => {
    element.textContent = t(element.getAttribute('data-i18n'));
  });
  root.querySelectorAll('[data-i18n-placeholder]').forEach((element) => {
    element.setAttribute('placeholder', t(element.getAttribute('data-i18n-placeholder')));
  });
  root.querySelectorAll('[data-i18n-title]').forEach((element) => {
    element.setAttribute('title', t(element.getAttribute('data-i18n-title')));
  });
  root.querySelectorAll('[data-i18n-aria-label]').forEach((element) => {
    element.setAttribute('aria-label', t(element.getAttribute('data-i18n-aria-label')));
  });

  const description = document.querySelector('meta[name="description"]');
  if (description) description.setAttribute('content', t('meta.description'));
}
