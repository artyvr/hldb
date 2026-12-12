import { api } from '../api.js';
import {
  AVAILABLE_LANGUAGES,
  applyTranslations,
  localizeValue,
  normalizeLanguage,
  t,
} from '../i18n/index.js';
import { backgroundUrl } from '../theme.js';
import { extractPalette } from '../utils/palette.js';
import { byId, createElement } from '../utils/dom.js';

const PENDING_BACKGROUND = '__pending__';
const BACKGROUND_TYPES = Object.freeze(['image/jpeg', 'image/png', 'image/webp']);
const BACKGROUND_EXTENSIONS = Object.freeze({
  jpg: 'image/jpeg',
  jpeg: 'image/jpeg',
  png: 'image/png',
  webp: 'image/webp',
});
const DEFAULT_MAX_BACKGROUND_SIZE = 10 * 1024 * 1024;

const FALLBACK_DEFAULTS = Object.freeze({
  title: 'Локальные сервисы',
  subtitle: 'Панель доступа к сервисам домашней сети',
  showHeading: false,
  refreshInterval: 60,
  language: 'ru',
  iconRepo: 'https://raw.githubusercontent.com/homarr-labs/dashboard-icons/main',
  background: 'assets/images/background.jpg',
  backgroundBlur: 14,
  themeName: 'lasthorizon',
  theme: {},
});

export class SettingsDialog {
  constructor({ onChanged, onMessage, onPreview, onCancel, confirm }) {
    this.dialog = byId('settings-dialog');
    this.form = byId('settings-form');
    this.error = byId('settings-error');
    this.save = byId('save-settings');
    this.backgroundSelect = byId('settings-background');
    this.backgroundFile = byId('settings-background-file');
    this.backgroundUpload = byId('settings-background-upload');
    this.backgroundUploadHint = byId('settings-background-upload-hint');
    this.backgroundPreview = byId('background-preview');
    this.backgroundBlur = byId('settings-background-blur');
    this.backgroundBlurValue = byId('settings-background-blur-value');
    this.languageSelect = byId('settings-language');
    this.colorsContainer = byId('settings-colors');
    this.themeName = byId('settings-theme-name');
    this.templateDescription = byId('template-description');
    this.generateButton = byId('theme-from-background');
    this.resetButton = byId('theme-reset');
    this.resetAllButton = byId('settings-reset-all');
    this.tabs = Array.from(this.dialog.querySelectorAll('[data-settings-tab]'));
    this.panels = Array.from(this.dialog.querySelectorAll('[data-settings-panel]'));

    this.onChanged = onChanged;
    this.onMessage = onMessage;
    this.onPreview = onPreview;
    this.onCancel = onCancel;
    this.confirm = confirm;
    this.restoreOnClose = false;
    this.template = null;
    this.settings = null;
    this.defaults = null;
    this.backgrounds = [];
    this.maxBackgroundSize = DEFAULT_MAX_BACKGROUND_SIZE;
    this.backgroundFormats = BACKGROUND_TYPES.slice();
    this.pendingBackgroundFile = null;
    this.pendingBackgroundUrl = '';

    AVAILABLE_LANGUAGES.forEach(({ code, name }) => {
      const option = document.createElement('option');
      option.value = code;
      option.textContent = name;
      this.languageSelect.append(option);
    });

    this.form.addEventListener('submit', (event) => this._save(event));
    this.dialog.querySelectorAll('[data-settings-close]').forEach((button) => {
      button.addEventListener('click', () => this.close());
    });
    this.dialog.addEventListener('click', (event) => {
      if (event.target === this.dialog) this.close();
    });
    this.dialog.addEventListener('close', () => {
      this._clearPendingBackground();
      if (this.restoreOnClose && this.onCancel) this.onCancel();
      this.restoreOnClose = false;
    });
    this.backgroundSelect.addEventListener('change', () => {
      if (this.backgroundSelect.value !== PENDING_BACKGROUND) {
        this._clearPendingBackground();
      }
      this._preview();
    });
    this.backgroundUpload.addEventListener('click', () => this.backgroundFile.click());
    this.backgroundFile.addEventListener('change', () => this._chooseBackgroundFile());
    this.backgroundBlur.addEventListener('input', () => {
      this._updateBlurLabel();
      this._preview();
    });
    this.languageSelect.addEventListener('change', () => this._preview());
    ['title', 'subtitle', 'showHeading'].forEach((name) => {
      const input = this.form.elements.namedItem(name);
      if (input) input.addEventListener('input', () => this._preview());
    });
    this.generateButton.addEventListener('click', () => this._generate());
    this.resetButton.addEventListener('click', () => this._reset());
    this.resetAllButton.addEventListener('click', () => this._resetAll());

    this.tabs.forEach((tab) => {
      tab.addEventListener('click', () => this._activateTab(tab.dataset.settingsTab));
      tab.addEventListener('keydown', (event) => this._onTabKey(event));
    });
  }

  _activateTab(name) {
    this.tabs.forEach((tab) => {
      const active = tab.dataset.settingsTab === name;
      tab.classList.toggle('is-active', active);
      tab.setAttribute('aria-selected', active ? 'true' : 'false');
      tab.tabIndex = active ? 0 : -1;
    });
    this.panels.forEach((panel) => {
      const active = panel.dataset.settingsPanel === name;
      panel.classList.toggle('is-active', active);
      panel.hidden = !active;
    });
  }

  _onTabKey(event) {
    const keys = ['ArrowLeft', 'ArrowRight', 'Home', 'End'];
    if (keys.indexOf(event.key) === -1) return;
    event.preventDefault();

    const index = this.tabs.indexOf(event.currentTarget);
    let target = index;
    if (event.key === 'ArrowLeft') target = (index - 1 + this.tabs.length) % this.tabs.length;
    if (event.key === 'ArrowRight') target = (index + 1) % this.tabs.length;
    if (event.key === 'Home') target = 0;
    if (event.key === 'End') target = this.tabs.length - 1;

    const tab = this.tabs[target];
    this._activateTab(tab.dataset.settingsTab);
    tab.focus();
  }

  async open() {
    try {
      const [settings, template, backgrounds] = await Promise.all([
        api.getSettings(),
        api.getThemeTemplate(),
        api.getBackgrounds(),
      ]);

      this.settings = settings;
      this.template = template;
      this.backgrounds = backgrounds.backgrounds || [];
      this.maxBackgroundSize = Number(backgrounds.maxSize) || DEFAULT_MAX_BACKGROUND_SIZE;
      if (Array.isArray(backgrounds.formats) && backgrounds.formats.length) {
        this.backgroundFormats = backgrounds.formats;
      }
      this.defaults = template.defaults || settings;
      this._renderColors();
      this._renderBackgrounds();
      this._updateBackgroundUploadHint();
      this._fill();
      this._activateTab('general');
      this.error.textContent = '';
      this.dialog.showModal();
    } catch (error) {
      if (this.onMessage) {
        this.onMessage(t('settings.openFailed', { error: error.message }));
      }
    }
  }

  close(restore = true) {
    this.restoreOnClose = restore;
    if (this.dialog.open) this.dialog.close();
  }

  retranslate() {
    applyTranslations(this.dialog);
    this._updateColorLabels();
    this._updateBackgroundLabels();
    this._updateBackgroundUploadHint();
    if (this.templateDescription) {
      this.templateDescription.textContent = t('settings.templateDescription');
    }
    this._updateBlurLabel();
  }

  _set(name, value) {
    this.form.elements.namedItem(name).value =
      value === undefined || value === null ? '' : value;
  }

  _colorLabel(key, fallback) {
    const translated = t('theme.colors.' + key);
    return translated === 'theme.colors.' + key ? (fallback || key) : translated;
  }

  _renderColors() {
    this.colorsContainer.replaceChildren();
    const definitions = (this.template && this.template.colors) || [];
    const theme = (this.settings && this.settings.theme) || {};

    definitions.forEach((definition) => {
      const value = theme[definition.key] || definition.default || '#b59790';
      const row = createElement('label', 'color-field');
      const input = document.createElement('input');
      input.type = 'color';
      input.name = 'color-' + definition.key;
      input.dataset.colorKey = definition.key;
      input.value = value;

      const label = createElement(
        'span',
        'color-field__label',
        this._colorLabel(definition.key, definition.label),
      );
      label.dataset.defaultLabel = definition.label || definition.key;
      const code = createElement('code', 'color-field__code', value);

      input.addEventListener('input', () => {
        code.textContent = input.value;
        this._preview();
      });

      row.append(input, label, code);
      this.colorsContainer.append(row);
    });

    this.templateDescription.textContent = t('settings.templateDescription');
  }

  _updateColorLabels() {
    this.colorsContainer.querySelectorAll('.color-field').forEach((row) => {
      const input = row.querySelector('input[data-color-key]');
      const label = row.querySelector('.color-field__label');
      if (!input || !label) return;
      label.textContent = this._colorLabel(
        input.dataset.colorKey,
        label.dataset.defaultLabel,
      );
    });
  }

  _renderBackgrounds() {
    this.backgroundSelect.replaceChildren();
    const items = (this.backgrounds && this.backgrounds) || [];
    items.forEach((item) => {
      const option = document.createElement('option');
      option.value = item.path;
      option.dataset.name = item.name;
      option.dataset.default = item.default ? 'true' : 'false';
      this.backgroundSelect.append(option);
    });
    this._updateBackgroundLabels();
  }

  _updateBackgroundLabels() {
    this.backgroundSelect.querySelectorAll('option').forEach((option) => {
      if (option.value === PENDING_BACKGROUND) {
        option.textContent = (option.dataset.name || option.value)
          + ' (' + t('settings.backgroundPending') + ')';
        return;
      }
      const suffix = option.dataset.default === 'true'
        ? ' (' + t('settings.backgroundDefault') + ')'
        : '';
      option.textContent = (option.dataset.name || option.value) + suffix;
    });
  }

  _updateBackgroundUploadHint() {
    if (!this.backgroundUploadHint) return;
    this.backgroundUploadHint.textContent = t('settings.backgroundUploadHint', {
      size: this._formatMegabytes(this.maxBackgroundSize),
    });
  }

  _formatMegabytes(bytes) {
    const megabytes = Number(bytes) / (1024 * 1024);
    if (!Number.isFinite(megabytes) || megabytes <= 0) return '10';
    return megabytes >= 1
      ? String(Math.round(megabytes))
      : String(Math.round(megabytes * 10) / 10);
  }

  _chooseBackgroundFile() {
    const file = this.backgroundFile.files && this.backgroundFile.files[0];
    this.backgroundFile.value = '';
    if (!file) return;

    this.error.textContent = '';
    const type = this._backgroundType(file);
    if (!type) {
      this.error.textContent = t('settings.backgroundUploadType');
      return;
    }
    if (file.size > this.maxBackgroundSize) {
      this.error.textContent = t('settings.backgroundUploadTooLarge', {
        size: this._formatMegabytes(this.maxBackgroundSize),
      });
      return;
    }

    this._clearPendingBackground();
    this.pendingBackgroundFile = file;
    this.pendingBackgroundUrl = URL.createObjectURL(file);

    const option = document.createElement('option');
    option.value = PENDING_BACKGROUND;
    option.dataset.name = file.name;
    option.dataset.pending = 'true';
    this.backgroundSelect.append(option);
    this.backgroundSelect.value = PENDING_BACKGROUND;
    this._updateBackgroundLabels();
    this._updatePreview();
    this._preview();
  }

  _backgroundType(file) {
    const declared = String((file && file.type) || '').toLowerCase();
    if (this.backgroundFormats.includes(declared)) return declared;

    const name = String((file && file.name) || '');
    const extension = name.includes('.') ? name.split('.').pop().toLowerCase() : '';
    const guessed = BACKGROUND_EXTENSIONS[extension];
    return this.backgroundFormats.includes(guessed) ? guessed : '';
  }

  _clearPendingBackground() {
    if (this.pendingBackgroundUrl) {
      URL.revokeObjectURL(this.pendingBackgroundUrl);
    }
    this.pendingBackgroundFile = null;
    this.pendingBackgroundUrl = '';
    if (this.backgroundSelect) {
      const pending = this.backgroundSelect.querySelector(
        'option[data-pending="true"]',
      );
      if (pending) pending.remove();
    }
    if (this.backgroundFile) this.backgroundFile.value = '';
  }

  _previewBackground() {
    return this.pendingBackgroundUrl || this.backgroundSelect.value || '';
  }

  _fill() {
    const settings = this.settings || {};
    this._set('title', localizeValue(settings.title, 'app.defaultTitle'));
    this._set('subtitle', localizeValue(settings.subtitle, 'app.defaultSubtitle'));
    this._set('iconRepo', settings.iconRepo);
    const headingToggle = this.form.elements.namedItem('showHeading');
    if (headingToggle) headingToggle.checked = settings.showHeading === true;
    this._set('refreshInterval', settings.refreshInterval);
    this._set('themeName', settings.themeName);
    const language = settings.language
      || (this.defaults && this.defaults.language)
      || FALLBACK_DEFAULTS.language;
    this.languageSelect.value = normalizeLanguage(language);
    if (settings.background) this.backgroundSelect.value = settings.background;

    const blur = settings.backgroundBlur === undefined
      ? (this.defaults && this.defaults.backgroundBlur)
      : settings.backgroundBlur;
    this._set('backgroundBlur', blur === undefined ? FALLBACK_DEFAULTS.backgroundBlur : blur);
    this._updateBlurLabel();

    const definitions = (this.template && this.template.colors) || [];
    definitions.forEach((definition) => {
      const input = this.form.elements.namedItem('color-' + definition.key);
      const code = input && input.parentNode.querySelector('.color-field__code');
      const value = (settings.theme && settings.theme[definition.key]) || definition.default;
      if (input) input.value = value;
      if (code) code.textContent = input ? input.value : value;
    });

    this._updatePreview();
  }

  _updatePreview() {
    const path = backgroundUrl(this._previewBackground());
    this.backgroundPreview.style.backgroundImage = path
      ? 'url(' + JSON.stringify(path) + ')'
      : 'none';
  }

  _updateBlurLabel() {
    if (!this.backgroundBlur || !this.backgroundBlurValue) return;
    this.backgroundBlurValue.textContent = this.backgroundBlur.value + ' px';
  }

  _currentTheme() {
    const theme = {};
    const definitions = (this.template && this.template.colors) || [];
    definitions.forEach((definition) => {
      const input = this.form.elements.namedItem('color-' + definition.key);
      if (input) theme[definition.key] = input.value;
    });
    return theme;
  }

  _currentPayload() {
    const value = (name) => this.form.elements.namedItem(name).value.trim();
    return {
      title: value('title'),
      subtitle: value('subtitle'),
      showHeading: Boolean(this.form.elements.namedItem('showHeading').checked),
      refreshInterval: Number(value('refreshInterval')),
      language: this.languageSelect.value,
      iconRepo: value('iconRepo'),
      background: this.backgroundSelect.value,
      backgroundBlur: Number(value('backgroundBlur')),
      themeName: value('themeName') || 'custom',
      theme: this._currentTheme(),
    };
  }

  _preview() {
    this._updatePreview();
    if (this.onPreview) {
      this.onPreview({
        theme: this._currentTheme(),
        background: this._previewBackground(),
        backgroundBlur: Number(this.backgroundBlur.value),
        language: this.languageSelect.value,
        title: this.form.elements.namedItem('title').value,
        subtitle: this.form.elements.namedItem('subtitle').value,
        showHeading: Boolean(this.form.elements.namedItem('showHeading').checked),
      });
    }
  }

  async _generate() {
    const path = this._previewBackground();
    const source = backgroundUrl(path);
    this.error.textContent = '';
    this.generateButton.disabled = true;
    this.generateButton.classList.add('is-busy');

    try {
      const theme = await extractPalette(source);
      this._applyThemeValues(theme);
      this.themeName.value = 'generated-' + String(path).split('/').pop().split('.')[0];
      this._preview();
      if (this.onMessage) this.onMessage(t('settings.generated'));
    } catch (error) {
      this.error.textContent = error.message;
    } finally {
      this.generateButton.disabled = false;
      this.generateButton.classList.remove('is-busy');
    }
  }

  _applyThemeValues(theme) {
    const definitions = (this.template && this.template.colors) || [];
    definitions.forEach((definition) => {
      const input = this.form.elements.namedItem('color-' + definition.key);
      const code = input && input.parentNode.querySelector('.color-field__code');
      const value = (theme && theme[definition.key]) || definition.default;
      if (input) input.value = value;
      if (code) code.textContent = value;
    });
  }

  _reset() {
    this._clearPendingBackground();
    const defaults = Object.assign({}, FALLBACK_DEFAULTS, this.defaults || {});
    this._applyThemeValues(defaults.theme);
    this.themeName.value = defaults.themeName || 'lasthorizon';
    if (defaults.background) this.backgroundSelect.value = defaults.background;
    this._set('backgroundBlur', defaults.backgroundBlur);
    this._updateBlurLabel();
    this._preview();
    if (this.onMessage) this.onMessage(t('settings.schemeReset'));
  }

  async _resetAll() {
    if (!this.confirm) return;

    const confirmed = await this.confirm({
      title: t('settings.resetAllConfirmTitle'),
      message: t('settings.resetAllConfirmMessage'),
      confirmLabel: t('settings.resetAllConfirm'),
    });
    if (!confirmed) return;

    this.error.textContent = '';
    this.resetAllButton.disabled = true;
    try {
      const result = await api.resetSettings();
      this._clearPendingBackground();
      this.settings = result;
      this.close(false);
      if (this.onChanged) await this.onChanged(result);
      if (this.onMessage) this.onMessage(t('settings.resetAllDone'));
    } catch (error) {
      this.error.textContent = t('settings.resetAllFailed', { error: error.message });
    } finally {
      this.resetAllButton.disabled = false;
    }
  }

  async _uploadPendingBackground() {
    if (!this.pendingBackgroundFile) return true;

    this.error.textContent = '';
    this.save.disabled = true;
    this.backgroundUpload.disabled = true;
    this.backgroundUpload.classList.add('is-busy');
    this.backgroundUploadHint.textContent = t('settings.backgroundUploading');

    try {
      const uploaded = await api.uploadBackground(this.pendingBackgroundFile);
      this._clearPendingBackground();
      if (!this.backgrounds.some((item) => item.path === uploaded.path)) {
        this.backgrounds.push({
          path: uploaded.path,
          name: uploaded.name,
          default: false,
        });
      }
      this._renderBackgrounds();
      this.backgroundSelect.value = uploaded.path;
      this._updatePreview();
      return true;
    } catch (error) {
      this.error.textContent = error.message;
      return false;
    } finally {
      this.save.disabled = false;
      this.backgroundUpload.disabled = false;
      this.backgroundUpload.classList.remove('is-busy');
      this._updateBackgroundUploadHint();
    }
  }

  async _save(event) {
    event.preventDefault();
    const payload = this._currentPayload();

    if (!payload.title) {
      this._activateTab('general');
      this.error.textContent = t('settings.titleRequired');
      return;
    }
    if (!Number.isFinite(payload.refreshInterval) || payload.refreshInterval < 15) {
      this._activateTab('general');
      this.error.textContent = t('settings.refreshInvalid');
      return;
    }
    if (payload.iconRepo && !/^https?:\/\/[^\s]+$/i.test(payload.iconRepo)) {
      this._activateTab('general');
      this.error.textContent = t('settings.iconRepoInvalid');
      return;
    }

    if (!(await this._uploadPendingBackground())) return;
    payload.background = this.backgroundSelect.value;

    this.error.textContent = '';
    this.save.disabled = true;

    try {
      const result = await api.saveSettings(payload);
      this.settings = result;
      this.close(false);
      if (this.onMessage) this.onMessage(t('settings.saved'));
      if (this.onChanged) await this.onChanged(result);
    } catch (error) {
      this.error.textContent = error.message;
    } finally {
      this.save.disabled = false;
    }
  }
}
