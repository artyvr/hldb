import { API } from './config.js';
import { getLanguage } from './i18n/index.js';

const JSON_HEADERS = { 'Content-Type': 'application/json' };

async function request(path, options = {}) {
  const headers = Object.assign(
    { 'Accept-Language': getLanguage() },
    options.headers || {},
  );
  const response = await fetch(path, { cache: 'no-store', ...options, headers });
  let data = null;

  try {
    data = await response.json();
  } catch (error) {
    data = null;
  }

  if (!response.ok) {
    throw new Error((data && data.error) || `HTTP ${response.status}`);
  }
  return data;
}

export const api = {
  getConfig: () => request(API.services),
  getIcons: () => request(API.icons),
  getSettings: () => request(API.settings),
  getThemeTemplate: () => request(API.themeTemplate),
  getBackgrounds: () => request(API.backgrounds),
  ping: (host, signal) =>
    request(`${API.ping}?host=${encodeURIComponent(host)}`, { signal }),

  saveSettings: (payload) =>
    request(API.settings, {
      method: 'POST',
      headers: JSON_HEADERS,
      body: JSON.stringify(payload),
    }),

  resetSettings: () =>
    request(`${API.settings}/reset`, {
      method: 'POST',
    }),

  uploadBackground: (file) =>
    request(API.backgrounds, {
      method: 'POST',
      headers: { 'Content-Type': file.type || 'application/octet-stream' },
      body: file,
    }),

  addService: (payload) =>
    request(API.services, {
      method: 'POST',
      headers: JSON_HEADERS,
      body: JSON.stringify(payload),
    }),

  updateService: (index, payload) =>
    request(`${API.services}/${index}`, {
      method: 'PUT',
      headers: JSON_HEADERS,
      body: JSON.stringify(payload),
    }),

  deleteService: (index) =>
    request(`${API.services}/${index}`, {
      method: 'DELETE',
    }),
};
