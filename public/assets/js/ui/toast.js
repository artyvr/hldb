import { TOAST_DELAY } from '../config.js';
import { byId } from '../utils/dom.js';

const toast = byId('toast');
let timer = null;

export function showToast(message) {
  toast.textContent = message;
  toast.classList.add('is-visible');
  clearTimeout(timer);
  timer = setTimeout(() => toast.classList.remove('is-visible'), TOAST_DELAY);
}
