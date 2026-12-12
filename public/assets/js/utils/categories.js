import { t } from '../i18n/index.js';

export const SERVICE_CATEGORIES = Object.freeze([
  'media',
  'network',
  'security',
  'infrastructure',
  'virtualization',
  'containers',
  'storage',
  'backup',
  'monitoring',
  'databases',
  'web',
  'development',
  'automation',
  'communication',
  'productivity',
  'smart-home',
  'gaming',
  'downloads',
  'cloud',
  'other',
]);

export const DEFAULT_CATEGORY = 'other';

export function normalizeCategory(value) {
  const text = String(value || '').trim().toLowerCase();
  return text || DEFAULT_CATEGORY;
}

export function categoryLabel(value) {
  const key = normalizeCategory(value);
  const label = t('categories.' + key);
  return label === 'categories.' + key ? key : label;
}
