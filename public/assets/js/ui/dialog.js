import { api } from '../api.js';
import { applyTranslations, t } from '../i18n/index.js';
import { state } from '../state.js';
import { byId } from '../utils/dom.js';
import {
  DEFAULT_CATEGORY,
  SERVICE_CATEGORIES,
  categoryLabel,
} from '../utils/categories.js';
import { serviceHost } from '../utils/service.js';

export class ServiceDialog {
  constructor({ onChanged, onMessage }) {
    this.dialog = byId('service-dialog');
    this.form = byId('service-form');
    this.title = byId('dialog-title');
    this.hint = byId('dialog-hint');
    this.error = byId('form-error');
    this.save = byId('save-service');
    this.category = byId('service-category');
    this.onChanged = onChanged;
    this.onMessage = onMessage;

    this._buildCategories();

    this.form.addEventListener('submit', (event) => this._save(event));
    this.dialog.querySelectorAll('[data-close]').forEach((button) => {
      button.addEventListener('click', () => this.close());
    });
    this.dialog.addEventListener('click', (event) => {
      if (event.target === this.dialog) this.close();
    });
    this.dialog.addEventListener('close', () => {
      state.editingIndex = null;
      state.original = null;
    });
  }

  openAdd() {
    this._prepare(null, null);
  }

  openEdit(index, service) {
    if (!service) return;
    this._prepare(index, service);
  }

  close() {
    if (this.dialog.open) this.dialog.close();
  }

  retranslate() {
    applyTranslations(this.dialog);
    const selected = this.category.value;
    this._buildCategories();
    if (selected) this._setCategory(selected);

    const editing = state.editingIndex !== null;
    this.title.textContent = t(editing ? 'serviceDialog.editTitle' : 'serviceDialog.addTitle');
    this.hint.textContent = t(editing ? 'serviceDialog.editHint' : 'serviceDialog.addHint');
    this.save.textContent = t(editing ? 'serviceDialog.saveEdit' : 'serviceDialog.save');
  }

  _buildCategories() {
    this.category.replaceChildren();
    SERVICE_CATEGORIES.forEach((value) => {
      const option = document.createElement('option');
      option.value = value;
      option.textContent = categoryLabel(value);
      this.category.append(option);
    });
  }

  _prepare(index, service) {
    state.editingIndex = index;
    state.original = index === null ? null : { ...service };

    this.form.reset();
    this.error.textContent = '';
    this._setCategory(service ? service.category : DEFAULT_CATEGORY);

    const editing = index !== null;
    this.title.textContent = t(editing ? 'serviceDialog.editTitle' : 'serviceDialog.addTitle');
    this.hint.textContent = t(editing ? 'serviceDialog.editHint' : 'serviceDialog.addHint');
    this.save.textContent = t(editing ? 'serviceDialog.saveEdit' : 'serviceDialog.save');

    if (service) {
      this._set('name', service.name);
      this._set('description', service.description);
      this._set('host', serviceHost(service));
      this._set('port', service.port);
      this._set('scheme', service.scheme || 'http');
      this._set('path', service.path || '/');
      this._set('icon', service.icon);
    }

    this.dialog.showModal();
    requestAnimationFrame(() => this.form.elements.namedItem('name').focus());
  }

  _set(name, value) {
    this.form.elements.namedItem(name).value =
      value === undefined || value === null ? '' : value;
  }

  _setCategory(value) {
    const category = String(value || '').trim() || DEFAULT_CATEGORY;
    let option = Array.from(this.category.options)
      .find((item) => item.value === category);
    if (!option) {
      option = document.createElement('option');
      option.value = category;
      option.textContent = categoryLabel(category);
      this.category.append(option);
    }
    this.category.value = category;
  }

  async _save(event) {
    event.preventDefault();

    const value = (name) => this.form.elements.namedItem(name).value.trim();
    const payload = {
      name: value('name'),
      description: value('description'),
      category: value('category') || DEFAULT_CATEGORY,
      host: value('host'),
      port: value('port'),
      scheme: value('scheme'),
      path: value('path') || '/',
      icon: value('icon'),
    };

    if (!payload.name || !payload.host) {
      this.error.textContent = t('serviceDialog.required');
      return;
    }

    // Ручные поля url/checkUrl сохраняются, только если адрес не менялся.
    if (state.original && payload.host === serviceHost(state.original)) {
      for (const key of ['url', 'checkUrl']) {
        if (state.original[key]) payload[key] = state.original[key];
      }
    }

    const isEdit = state.editingIndex !== null;
    const index = state.editingIndex;
    this.save.disabled = true;
    this.error.textContent = '';

    try {
      const result = isEdit
        ? await api.updateService(index, payload)
        : await api.addService(payload);

      this.close();
      if (this.onMessage) this.onMessage(this._message(result, isEdit));
      if (this.onChanged) await this.onChanged();
    } catch (error) {
      this.error.textContent = error.message;
    } finally {
      this.save.disabled = false;
    }
  }

  _message(result, isEdit) {
    const key = (isEdit ? 'updated' : 'added') + (result.icon_downloaded ? 'Icon' : '');
    return t('serviceDialog.' + key);
  }
}
