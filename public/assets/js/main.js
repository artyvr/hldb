import { api } from './api.js';
import { DEFAULT_REFRESH_SECONDS, MIN_REFRESH_SECONDS } from './config.js';
import {
  applyTranslations,
  getLocaleCode,
  localizeValue,
  normalizeLanguage,
  setLanguage,
  t,
} from './i18n/index.js';
import { state } from './state.js';
import { applyTheme } from './theme.js';
import { byId, createElement } from './utils/dom.js';
import { serviceAddress } from './utils/service.js';
import { createCalendar } from './ui/calendar.js';
import { runChecks } from './ui/checks.js';
import { ConfirmDialog } from './ui/confirm-dialog.js';
import { ServiceDialog } from './ui/dialog.js';
import { MonthCalendar } from './ui/month-calendar.js';
import { SettingsDialog } from './ui/settings-dialog.js';
import { updateCounts } from './ui/status.js';
import { showToast } from './ui/toast.js';
import { renderNotice, renderTiles } from './ui/tiles.js';

const els = {
  tiles: byId('tiles'),
  refresh: byId('refresh'),
  add: byId('add-service'),
  search: byId('search-services'),
  searchPanel: byId('search-panel'),
  searchInput: byId('search-input'),
  searchClear: byId('search-clear'),
  searchStatus: byId('search-status'),
  settings: byId('open-settings'),
  heading: byId('dashboard-heading'),
  title: byId('dashboard-title'),
  subtitle: byId('dashboard-subtitle'),
  online: byId('count-online'),
  total: byId('count-total'),
};

const monthCalendar = new MonthCalendar();
const calendar = createCalendar(byId('calendar'), {
  onOpen: () => monthCalendar.open(),
});

const serviceDialog = new ServiceDialog({
  onChanged: loadConfig,
  onMessage: showToast,
});

const confirmDialog = new ConfirmDialog();

const settingsDialog = new SettingsDialog({
  onChanged: (settings) => applySettings(settings, true),
  onMessage: showToast,
  confirm: (options) => confirmDialog.open(options),
  onPreview: (view) => {
    if (view.language !== undefined) applyLanguage(view.language, { render: true });
    applyTheme(view.theme, view.background, view.backgroundBlur);
    if (view.title !== undefined) {
      const rawTitle = String(view.title || '').trim();
      const title = rawTitle ? localizeValue(rawTitle, 'app.defaultTitle') : 'HLDB';
      els.title.textContent = title;
      document.title = title + ' — HLDB';
    }
    if (view.subtitle !== undefined) {
      const rawSubtitle = String(view.subtitle || '').trim();
      els.subtitle.textContent = rawSubtitle
        ? localizeValue(rawSubtitle, 'app.defaultSubtitle')
        : '';
    }
    if (view.showHeading !== undefined) els.heading.hidden = !view.showHeading;
  },
  onCancel: () => applySettings(state.settings, false),
});

let searchQuery = '';
let appliedLanguage = null;

init();

async function init() {
  calendar?.start();

  els.add.addEventListener('click', () => serviceDialog.openAdd());
  els.settings.addEventListener('click', () => settingsDialog.open());
  els.refresh.addEventListener('click', () => runChecksNow(true));
  els.search.addEventListener('click', toggleSearch);
  els.searchInput.addEventListener('input', () => {
    searchQuery = els.searchInput.value;
    applySearch();
  });
  els.searchInput.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape') return;
    event.preventDefault();
    if (searchQuery) {
      clearSearch();
    } else {
      closeSearch();
    }
  });
  els.searchClear.addEventListener('click', () => {
    clearSearch();
    els.searchInput.focus();
  });
  document.addEventListener('click', (event) => {
    if (!els.searchPanel.classList.contains('is-open')) return;
    if (els.searchPanel.contains(event.target)) return;
    closeSearch(false);
  });

  els.tiles.addEventListener('click', async (event) => {
    const editButton = event.target.closest('[data-edit]');
    if (editButton) {
      const index = Number(editButton.dataset.edit);
      serviceDialog.openEdit(index, state.services[index]);
      return;
    }

    const deleteButton = event.target.closest('[data-delete]');
    if (!deleteButton) return;

    const index = Number(deleteButton.dataset.delete);
    const service = state.services[index];
    const name = (service && service.name) || t('tiles.unnamed');
    const address = service ? serviceAddress(service) : '';
    const target = address && address !== '—'
      ? t('confirmDialog.targetWithAddress', { name, address })
      : t('confirmDialog.target', { name });

    const confirmed = await confirmDialog.open({
      title: t('confirmDialog.deleteTitle'),
      message: t('confirmDialog.deleteMessage', { target }),
      confirmLabel: t('confirmDialog.delete'),
    });
    if (!confirmed) return;

    deleteButton.disabled = true;
    try {
      await api.deleteService(index);
      showToast(t('confirmDialog.deleted', { name }));
      await loadConfig();
    } catch (error) {
      deleteButton.disabled = false;
      showToast(t('confirmDialog.deleteFailed', { error: error.message }));
    }
  });

  applyLanguage('ru', { render: false });
  await loadSettings();
  await loadConfig();
}

function applyLanguage(language, { render = false } = {}) {
  const code = normalizeLanguage(language);
  setLanguage(code);
  if (code === appliedLanguage) return code;

  appliedLanguage = code;
  applyTranslations();
  calendar?.retranslate();
  monthCalendar.retranslate();
  serviceDialog.retranslate();
  settingsDialog.retranslate();
  if (render && state.services.length) renderServices();
  return code;
}

async function loadSettings() {
  try {
    const settings = await api.getSettings();
    applySettings(settings, true);
  } catch (error) {
    console.error(t('load.settingsError'), error);
    applyTheme(null);
    restartRefreshTimer();
  }
}

function applySettings(settings, restartTimer) {
  state.settings = settings || null;
  applyLanguage((settings && settings.language) || 'ru', {
    render: state.services.length > 0,
  });

  const rawTitle = settings ? String(settings.title || '').trim() : '';
  const rawSubtitle = settings ? String(settings.subtitle || '').trim() : '';
  const title = rawTitle
    ? localizeValue(rawTitle, 'app.defaultTitle')
    : 'HLDB';
  const subtitle = rawSubtitle
    ? localizeValue(rawSubtitle, 'app.defaultSubtitle')
    : '';
  const showHeading = Boolean(settings && settings.showHeading);

  document.title = title + ' — HLDB';
  els.title.textContent = title;
  els.subtitle.textContent = subtitle;
  els.heading.hidden = !showHeading;
  if (settings) {
    applyTheme(settings.theme, settings.background, settings.backgroundBlur);
  } else {
    applyTheme(null);
  }

  if (restartTimer) restartRefreshTimer();
}

function restartRefreshTimer() {
  clearInterval(state.refreshTimer);
  const settings = state.settings || {};
  const seconds = Math.max(
    MIN_REFRESH_SECONDS,
    Number(settings.refreshInterval) || DEFAULT_REFRESH_SECONDS,
  );
  state.refreshTimer = setInterval(() => runChecksNow(false), seconds * 1000);
}

async function loadConfig() {
  try {
    const config = await api.getConfig();
    state.services = Array.isArray(config) ? config : (config && config.services) || [];
    if (!Array.isArray(state.services)) {
      throw new Error('services');
    }

    renderServices();
  } catch (error) {
    console.error(t('load.configError'), error);
    renderNotice(
      els.tiles,
      t('load.configTitle'),
      t('load.configDetail', { error: error.message }),
    );
    applySearch();
    updateCounts(els.tiles, els.online, els.total);
  }
}

function renderServices() {
  renderTiles(els.tiles, state.services);
  applySearch();
  updateCounts(els.tiles, els.online, els.total);
  runChecksNow(false);
}

function toggleSearch() {
  if (els.searchPanel.classList.contains('is-open')) {
    closeSearch();
  } else {
    openSearch();
  }
}

function openSearch() {
  els.searchPanel.classList.add('is-open');
  els.search.setAttribute('aria-expanded', 'true');
  els.searchInput.focus();
  els.searchInput.select();
}

function closeSearch(restoreFocus = true) {
  els.searchPanel.classList.remove('is-open');
  els.search.setAttribute('aria-expanded', 'false');
  clearSearch();
  if (restoreFocus) els.search.focus();
}

function clearSearch() {
  searchQuery = '';
  els.searchInput.value = '';
  applySearch();
}

function normalizeSearch(value) {
  return String(value || '')
    .toLocaleLowerCase(getLocaleCode())
    .replace(/ё/g, 'е')
    .trim()
    .split(/\s+/)
    .filter(Boolean);
}

function applySearch() {
  const query = String(searchQuery || '').trim();
  searchQuery = query;
  const tokens = normalizeSearch(query);
  const tiles = Array.from(els.tiles.querySelectorAll('.tile'));

  if (!tiles.length) {
    setSearchStatus('');
    els.searchClear.hidden = true;
    removeSearchEmpty();
    updateGroupCounts(tiles);
    return;
  }

  let matches = 0;
  tiles.forEach((tile) => {
    const visible = tokens.every((token) => (tile.dataset.search || '').includes(token));
    tile.hidden = !visible;
    if (visible) matches += 1;
  });

  els.searchClear.hidden = !query;
  updateGroupCounts(tiles);

  if (!tokens.length) {
    setSearchStatus('');
    removeSearchEmpty();
    return;
  }

  if (matches) {
    setSearchStatus(
      t('search.found', { matches, total: tiles.length }),
      t('search.foundLabel', { matches, total: tiles.length }),
    );
    removeSearchEmpty();
    return;
  }

  setSearchStatus(t('search.found', { matches: 0, total: tiles.length }), t('search.none'));
  showSearchEmpty();
}

function updateGroupCounts(tiles) {
  const counts = new Map();
  tiles.forEach((tile) => {
    if (tile.hidden) return;
    const key = tile.dataset.category || 'other';
    counts.set(key, (counts.get(key) || 0) + 1);
  });

  els.tiles.querySelectorAll('.tile-group').forEach((heading) => {
    const count = counts.get(heading.dataset.category) || 0;
    heading.hidden = count === 0;
    const badge = heading.querySelector('.tile-group__count');
    if (badge) badge.textContent = String(count);
  });
}

function setSearchStatus(text, label) {
  els.searchStatus.textContent = text;
  if (label) {
    els.searchStatus.title = label;
    els.searchStatus.setAttribute('aria-label', label);
  } else {
    els.searchStatus.removeAttribute('title');
    els.searchStatus.removeAttribute('aria-label');
  }
}

function showSearchEmpty() {
  if (els.tiles.querySelector('.notice--search')) return;
  const notice = createElement('div', 'notice notice--search');
  notice.append(
    createElement('strong', '', t('search.emptyTitle')),
    createElement('span', '', t('search.emptyDetail')),
  );
  els.tiles.append(notice);
}

function removeSearchEmpty() {
  const notice = els.tiles.querySelector('.notice--search');
  if (notice) notice.remove();
}

function runChecksNow(manual) {
  const tiles = Array.from(els.tiles.querySelectorAll('.tile'))
    .sort((first, second) => (
      Number(first.dataset.serviceIndex) - Number(second.dataset.serviceIndex)
    ));
  if (!tiles.length) return;

  els.refresh.disabled = true;
  els.refresh.classList.add('is-busy');

  runChecks(tiles, state.services, () => {
    els.refresh.disabled = false;
    els.refresh.classList.remove('is-busy');
    updateCounts(els.tiles, els.online, els.total);
    if (manual) showToast(t('status.checkComplete'));
  });
}
