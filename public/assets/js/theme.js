/* Применение цветовой схемы к CSS-переменным. */

const FALLBACK = Object.freeze({
  bg: '#0c0b0c',
  bgDeep: '#080708',
  surface: '#201b1e',
  surfaceSolid: '#0c0b0c',
  text: '#fafcfb',
  muted: '#797b80',
  border: '#d6d3de',
  accent: '#b59790',
  accent2: '#a5a0b6',
  online: '#87a9b0',
  offline: '#c38b7b',
  checking: '#e2c1b8',
});

const DEFAULT_BACKGROUND_BLUR = 14;
const MAX_BACKGROUND_BLUR = 40;

export function backgroundUrl(value) {
  const text = String(value || '').trim();
  if (!text) return '';
  if (/^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(text)) return text;
  return text.charAt(0) === '/' ? text : '/' + text;
}

function normalizeHex(value) {
  let text = String(value || '').trim().toLowerCase();
  if (!text) return FALLBACK.accent;
  text = text.charAt(0) === '#' ? text.slice(1) : text;
  if (/^[0-9a-f]{3}$/.test(text)) {
    text = text.charAt(0) + text.charAt(0) + text.charAt(1) + text.charAt(1) + text.charAt(2) + text.charAt(2);
  }
  if (!/^[0-9a-f]{6}$/.test(text)) return FALLBACK.accent;
  return '#' + text;
}

function toRgb(hex) {
  const value = normalizeHex(hex).slice(1);
  return {
    r: parseInt(value.slice(0, 2), 16),
    g: parseInt(value.slice(2, 4), 16),
    b: parseInt(value.slice(4, 6), 16),
  };
}

function toHex(rgb) {
  const part = (number) => Math.max(0, Math.min(255, Math.round(number))).toString(16).padStart(2, '0');
  return '#' + part(rgb.r) + part(rgb.g) + part(rgb.b);
}

function mix(first, second, weight) {
  const a = typeof first === 'string' ? toRgb(first) : first;
  const b = typeof second === 'string' ? toRgb(second) : second;
  return {
    r: a.r + (b.r - a.r) * weight,
    g: a.g + (b.g - a.g) * weight,
    b: a.b + (b.b - a.b) * weight,
  };
}

function rgba(hex, alpha) {
  const rgb = toRgb(hex);
  return `rgba(${rgb.r}, ${rgb.g}, ${rgb.b}, ${alpha})`;
}

export function getDefaultTheme() {
  return Object.assign({}, FALLBACK);
}

export function applyTheme(theme, background, backgroundBlur = DEFAULT_BACKGROUND_BLUR) {
  const value = theme || FALLBACK;
  const resolved = {};
  Object.keys(FALLBACK).forEach((key) => {
    resolved[key] = normalizeHex(
      value[key] === undefined || value[key] === null ? FALLBACK[key] : value[key]
    );
  });

  const accentHover = toHex(mix(resolved.accent, { r: 255, g: 255, b: 255 }, 0.16));
  const vars = {
    '--bg': resolved.bg,
    '--bg-deep': resolved.bgDeep,
    '--surface-base': resolved.surface,
    '--surface-solid': rgba(resolved.surfaceSolid, 0.97),
    '--text': resolved.text,
    '--muted': resolved.muted,
    '--border': rgba(resolved.border, 0.12),
    '--border-hover': rgba(resolved.accent, 0.5),
    '--accent': resolved.accent,
    '--accent-hover': accentHover,
    '--accent-soft': rgba(resolved.accent, 0.13),
    '--accent-strong': rgba(resolved.accent, 0.92),
    '--accent-2': resolved.accent2,
    '--accent-line': rgba(resolved.accent, 0.38),
    '--accent-line-mid': rgba(resolved.accent, 0.45),
    '--accent-line-strong': rgba(resolved.accent, 0.65),
    '--accent-tint': rgba(resolved.accent, 0.22),
    '--accent-tint-soft': rgba(resolved.accent, 0.12),
    '--accent-focus': rgba(resolved.accent, 0.62),
    '--online': resolved.online,
    '--offline': resolved.offline,
    '--checking': resolved.checking,
    '--surface': rgba(resolved.surface, 0.55),
    '--surface-hover': rgba(resolved.accent, 0.14),
    '--surface-input': rgba(resolved.surface, 0.72),
    '--scrim': rgba(resolved.bg, 0.42),
    '--scrim-strong': rgba(resolved.bgDeep, 0.72),
    '--blob-one': resolved.accent,
    '--blob-two': toHex(mix(resolved.accent2, resolved.bgDeep, 0.4)),
    '--grid-line': rgba(resolved.text, 0.035),
    '--icon-bg': rgba(resolved.surface, 0.65),
    '--icon-border': rgba(resolved.border, 0.09),
    '--online-glow': rgba(resolved.online, 0.7),
    '--accent2-glow': rgba(resolved.accent2, 0.75),
    '--toast-bg': rgba(resolved.bg, 0.94),
    '--toast-shadow': rgba(resolved.bgDeep, 0.4),
    '--input-placeholder': toHex(mix(resolved.text, resolved.bg, 0.6)),
    '--shadow': rgba(resolved.bgDeep, 0.3),
    '--shadow-hover': rgba(resolved.bgDeep, 0.46),
    '--tile-top': rgba(resolved.accent, 0.13),
    '--tile-base': rgba(resolved.surface, 0.58),
    '--tile-top-hover': rgba(resolved.accent, 0.19),
    '--tile-base-hover': rgba(resolved.surface, 0.66),
    '--tile-ring': rgba(resolved.accent, 0.1),
    '--tile-glow': rgba(resolved.accent, 0.2),
    '--tile-shine': rgba(resolved.checking, 0.1),
    '--danger-soft': rgba(resolved.offline, 0.06),
    '--danger-border': rgba(resolved.offline, 0.4),
    '--checking-soft': rgba(resolved.checking, 0.1),
    '--checking-border': rgba(resolved.checking, 0.22),
    '--online-soft': rgba(resolved.online, 0.12),
    '--online-border': rgba(resolved.online, 0.26),
    '--offline-soft': rgba(resolved.offline, 0.11),
    '--offline-border': rgba(resolved.offline, 0.24),
    '--primary-text': resolved.bg,
  };

  const root = document.documentElement;
  Object.keys(vars).forEach((key) => root.style.setProperty(key, vars[key]));

  const blurValue = Number(backgroundBlur);
  const blur = Number.isFinite(blurValue)
    ? Math.max(0, Math.min(MAX_BACKGROUND_BLUR, Math.round(blurValue)))
    : DEFAULT_BACKGROUND_BLUR;
  root.style.setProperty('--background-blur', blur + 'px');

  if (background) {
    const path = backgroundUrl(background);
    root.style.setProperty('--background-image', 'url(' + JSON.stringify(path) + ')');
  }

  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute('content', resolved.bg);

  return resolved;
}
