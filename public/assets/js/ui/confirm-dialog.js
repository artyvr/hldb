import { t } from '../i18n/index.js';
import { byId } from '../utils/dom.js';
import { TRASH_ICON } from '../utils/icons.js';

export class ConfirmDialog {
  constructor() {
    this.dialog = byId('confirm-dialog');
    this.title = byId('confirm-title');
    this.message = byId('confirm-text');
    this.accept = byId('confirm-accept');
    this.cancel = byId('confirm-cancel');
    this.icon = byId('confirm-icon');
    this.pending = null;

    this.icon.innerHTML = TRASH_ICON;

    this.accept.addEventListener('click', () => this._settle(true));
    this.dialog.querySelectorAll('[data-confirm-cancel]').forEach((button) => {
      button.addEventListener('click', () => this._settle(false));
    });
    this.dialog.addEventListener('click', (event) => {
      if (event.target === this.dialog) this._settle(false);
    });
    this.dialog.addEventListener('close', () => this._settle(false, true));
  }

  open(options) {
    if (this.dialog.open) return Promise.resolve(false);

    const config = options || {};
    this.title.textContent = config.title || t('confirmDialog.title');
    this.message.textContent = config.message || t('confirmDialog.message');
    this.accept.textContent = config.confirmLabel || t('confirmDialog.confirm');

    return new Promise((resolve) => {
      this.pending = resolve;
      this.dialog.showModal();
      requestAnimationFrame(() => this.cancel.focus());
    });
  }

  _settle(value, fromClose) {
    if (!this.pending) return;

    const resolve = this.pending;
    this.pending = null;
    if (!fromClose && this.dialog.open) this.dialog.close();
    resolve(value);
  }
}
