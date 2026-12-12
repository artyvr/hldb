import { t } from '../i18n/index.js';
/* Создание цветовой схемы из изображения фона: только Canvas API. */

function clamp(value, minimum, maximum) {
  return Math.max(minimum, Math.min(maximum, value));
}

function toHex(rgb) {
  const part = (number) => clamp(Math.round(number), 0, 255).toString(16).padStart(2, '0');
  return '#' + part(rgb.r) + part(rgb.g) + part(rgb.b);
}

function mix(first, second, weight) {
  return {
    r: first.r + (second.r - first.r) * weight,
    g: first.g + (second.g - first.g) * weight,
    b: first.b + (second.b - first.b) * weight,
  };
}

function rgbToHsl(rgb) {
  const r = rgb.r / 255;
  const g = rgb.g / 255;
  const b = rgb.b / 255;
  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  const lightness = (max + min) / 2;
  let hue = 0;
  let saturation = 0;

  if (max !== min) {
    const delta = max - min;
    saturation = lightness > 0.5 ? delta / (2 - max - min) : delta / (max + min);
    if (max === r) hue = ((g - b) / delta + (g < b ? 6 : 0));
    else if (max === g) hue = (b - r) / delta + 2;
    else hue = (r - g) / delta + 4;
    hue *= 60;
  }

  return { h: hue, s: saturation, l: lightness };
}

function hslToRgb(hue, saturation, lightness) {
  const h = ((hue % 360) + 360) % 360 / 360;
  if (saturation === 0) {
    const value = Math.round(lightness * 255);
    return { r: value, g: value, b: value };
  }

  const q = lightness < 0.5 ? lightness * (1 + saturation) : lightness + saturation - lightness * saturation;
  const p = 2 * lightness - q;
  const convert = (t) => {
    let value = t;
    if (value < 0) value += 1;
    if (value > 1) value -= 1;
    if (value < 1 / 6) return p + (q - p) * 6 * value;
    if (value < 1 / 2) return q;
    if (value < 2 / 3) return p + (q - p) * (2 / 3 - value) * 6;
    return p;
  };

  return {
    r: convert(h + 1 / 3) * 255,
    g: convert(h) * 255,
    b: convert(h - 1 / 3) * 255,
  };
}

function hueDistance(first, second) {
  const difference = Math.abs(first - second) % 360;
  return difference > 180 ? 360 - difference : difference;
}

function luminance(rgb) {
  return (0.2126 * rgb.r + 0.7152 * rgb.g + 0.0722 * rgb.b) / 255;
}

function collect(image) {
  const canvas = document.createElement('canvas');
  canvas.width = 72;
  canvas.height = 72;
  const context = canvas.getContext('2d', { willReadFrequently: true });
  if (!context) throw new Error(t('palette.canvasUnavailable'));

  context.drawImage(image, 0, 0, canvas.width, canvas.height);
  const pixels = context.getImageData(0, 0, canvas.width, canvas.height).data;
  const buckets = new Map();

  for (let index = 0; index < pixels.length; index += 4) {
    if (pixels[index + 3] < 200) continue;
    const rgb = { r: pixels[index], g: pixels[index + 1], b: pixels[index + 2] };
    const key = `${rgb.r >> 4}-${rgb.g >> 4}-${rgb.b >> 4}`;
    let bucket = buckets.get(key);
    if (!bucket) {
      bucket = { r: 0, g: 0, b: 0, count: 0 };
      buckets.set(key, bucket);
    }
    bucket.r += rgb.r;
    bucket.g += rgb.g;
    bucket.b += rgb.b;
    bucket.count += 1;
  }

  const colors = [];
  buckets.forEach((bucket) => {
    const rgb = {
      r: bucket.r / bucket.count,
      g: bucket.g / bucket.count,
      b: bucket.b / bucket.count,
    };
    const hsl = rgbToHsl(rgb);
    const light = luminance(rgb);
    const usable = light > 0.04 && light < 0.97 ? 1 : 0.3;
    colors.push({
      rgb: rgb,
      h: hsl.h,
      s: hsl.s,
      l: hsl.l,
      light: light,
      score: bucket.count * (1 + hsl.s * 1.7) * usable,
    });
  });

  colors.sort((first, second) => second.score - first.score);
  return colors.slice(0, 14);
}

function buildTheme(colors) {
  if (!colors.length) throw new Error(t('palette.noColors'));

  const dark = colors.slice(0, 8).slice().sort((a, b) => a.light - b.light)[0];
  const saturated = colors
    .slice()
    .filter((item) => item.light > 0.1 && item.light < 0.92)
    .sort((a, b) => b.s - a.s);

  const accentSource = saturated[0] || colors[0];
  const secondSource =
    saturated.find((item) => hueDistance(item.h, accentSource.h) > 35) ||
    saturated[1] ||
    accentSource;

  const darkRgb = dark.rgb;
  const isDark = dark.light < 0.5;
  const text = isDark ? '#fafcfb' : '#0c0b0c';
  const textRgb = isDark ? { r: 250, g: 252, b: 251 } : { r: 12, g: 11, b: 12 };
  const black = { r: 0, g: 0, b: 0 };

  const accentLight = isDark ? 0.68 : 0.4;
  const accent = toHex(hslToRgb(accentSource.h, Math.max(accentSource.s, 0.35), accentLight));
  const accent2 = toHex(hslToRgb(secondSource.h, Math.max(secondSource.s, 0.28), isDark ? 0.64 : 0.42));
  const onlineLight = isDark ? 0.68 : 0.38;
  const offlineLight = isDark ? 0.66 : 0.42;
  const checkingLight = isDark ? 0.78 : 0.45;

  return {
    bg: toHex(darkRgb),
    bgDeep: toHex(mix(darkRgb, black, 0.35)),
    surface: toHex(mix(darkRgb, textRgb, 0.16)),
    surfaceSolid: toHex(mix(darkRgb, black, 0.12)),
    text: text,
    muted: toHex(mix(textRgb, darkRgb, 0.52)),
    border: toHex(mix(textRgb, darkRgb, 0.28)),
    accent: accent,
    accent2: accent2,
    online: toHex(hslToRgb(accentSource.h + 45, 0.34, onlineLight)),
    offline: toHex(hslToRgb(accentSource.h - 40, 0.46, offlineLight)),
    checking: toHex(hslToRgb(accentSource.h + 12, 0.36, checkingLight)),
  };
}

export function extractPalette(source) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => {
      try {
        resolve(buildTheme(collect(image)));
      } catch (error) {
        reject(error);
      }
    };
    image.onerror = () => reject(new Error(t('palette.imageLoad')));
    image.src = source;
  });
}
