import { getLocaleCode, t } from '../i18n/index.js';
import { createElement } from '../utils/dom.js';

export function createStatus(kind) {
  const badge = createElement('span', `status status--${kind}`);
  badge.dataset.status = 'checking';
  badge.title = t('status.checkTitle', { kind: kind.toUpperCase() });

  badge.append(
    createElement('span', 'status__dot'),
    createElement('span', 'status__label', kind.toUpperCase()),
    createElement('span', 'status__text', t('status.checking')),
  );
  return badge;
}

export function setStatus(tile, kind, status, detail) {
  const badge = tile && tile.querySelector(`.status--${kind}`);
  if (!badge) return;

  badge.dataset.status = status;
  badge.querySelector('.status__text').textContent = detail || t('status.' + status);
  badge.title = t('status.lastCheck', {
    kind: kind.toUpperCase(),
    time: new Date().toLocaleTimeString(getLocaleCode(), { hour12: false }),
  });
}

export function updateCounts(container, onlineNode, totalNode) {
  const count = container.querySelectorAll('.tile').length;
  totalNode.textContent = String(count);
  onlineNode.textContent = String(
    container.querySelectorAll('.status--http[data-status="online"]').length,
  );
}
