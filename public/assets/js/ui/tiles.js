import { getLocaleCode, t } from '../i18n/index.js';
import { createElement } from '../utils/dom.js';
import {
  DEFAULT_CATEGORY,
  SERVICE_CATEGORIES,
  categoryLabel,
  normalizeCategory,
} from '../utils/categories.js';
import { EDIT_ICON, TRASH_ICON } from '../utils/icons.js';
import { serviceAddress, serviceUrl } from '../utils/service.js';
import { createStatus } from './status.js';

export function renderTiles(container, services) {
  container.replaceChildren();

  if (!services.length) {
    renderNotice(
      container,
      t('tiles.emptyTitle'),
      t('tiles.emptyDetail'),
    );
    return [];
  }

  const tiles = new Array(services.length);

  groupServices(services).forEach((group) => {
    const heading = createElement('div', 'tile-group');
    heading.dataset.category = group.value;
    heading.append(
      createElement('h2', 'tile-group__title', group.label),
      createElement('span', 'tile-group__count', String(group.items.length)),
    );
    container.append(heading);

    group.items.forEach(({ service, index }) => {
      const tile = createTile(service, index);
      tiles[index] = tile;
      container.append(tile);
    });
  });

  return tiles.filter(Boolean);
}

function groupServices(services) {
  const buckets = new Map();
  services.forEach((service, index) => {
    const key = normalizeCategory(service.category);
    if (!buckets.has(key)) buckets.set(key, []);
    buckets.get(key).push({ service, index });
  });

  const groups = [];
  SERVICE_CATEGORIES.forEach((value) => {
    if (value === DEFAULT_CATEGORY) return;
    const items = buckets.get(value);
    if (!items) return;
    groups.push({ value, label: categoryLabel(value), items });
    buckets.delete(value);
  });

  const unknown = Array.from(buckets.keys())
    .filter((key) => key !== DEFAULT_CATEGORY)
    .sort((first, second) => (
      categoryLabel(first).localeCompare(categoryLabel(second), getLocaleCode())
    ));
  unknown.forEach((key) => {
    groups.push({ value: key, label: categoryLabel(key), items: buckets.get(key) });
  });

  const other = buckets.get(DEFAULT_CATEGORY);
  if (other) {
    groups.push({
      value: DEFAULT_CATEGORY,
      label: categoryLabel(DEFAULT_CATEGORY),
      items: other,
    });
  }

  return groups;
}

function createTile(service, index) {
  const tile = createElement('article', 'tile');
  tile.dataset.serviceIndex = String(index);
  tile.dataset.category = normalizeCategory(service.category);
  tile.style.setProperty('--delay', `${Math.min(index, 12) * 70}ms`);
  tile.dataset.search = [
    service.name,
    service.description,
    serviceAddress(service),
    serviceUrl(service),
    service.host,
    service.ip,
    service.address,
    service.port,
    service.path,
    service.url,
    service.category,
    categoryLabel(service.category),
  ]
    .filter((value) => value && value !== '#' && value !== '—')
    .join(' ')
    .toLocaleLowerCase(getLocaleCode())
    .replace(/ё/g, 'е');

  const link = createElement('a', 'tile__link');
  const url = serviceUrl(service);
  const serviceName = service.name || t('tiles.unnamed');
  link.setAttribute('aria-label', t('tiles.open', { name: serviceName }));
  if (url === '#') {
    link.setAttribute('aria-disabled', 'true');
  } else {
    link.href = url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
  }

  const content = createElement('div', 'tile__content');

  const top = createElement('div', 'tile__top');
  const iconBox = createElement('span', 'tile__icon');
  const image = createElement('img');
  image.src = service.icon || '/favicon.png';
  image.alt = '';
  image.loading = 'lazy';
  iconBox.append(image);

  const checks = createElement('span', 'checks');
  checks.append(createStatus('http'), createStatus('ping'));
  top.append(iconBox, checks);

  const body = createElement('div', 'tile__body');
  body.append(createElement('span', 'tile__name', serviceName));
  if (service.description) {
    body.append(createElement('span', 'tile__desc', service.description));
  }
  body.append(createElement('span', 'tile__addr', serviceAddress(service)));

  const footer = createElement('div', 'tile__footer');
  const actions = createElement('span', 'tile__actions');

  const edit = createElement('button', 'tile__edit');
  edit.type = 'button';
  edit.dataset.edit = String(index);
  edit.title = t('tiles.edit');
  edit.setAttribute('aria-label', t('tiles.editAria', { name: serviceName }));
  const pencil = createElement('span');
  pencil.innerHTML = EDIT_ICON;
  edit.append(pencil);

  const remove = createElement('button', 'tile__delete');
  remove.type = 'button';
  remove.dataset.delete = String(index);
  remove.title = t('tiles.delete');
  remove.setAttribute('aria-label', t('tiles.deleteAria', { name: serviceName }));
  const trash = createElement('span');
  trash.innerHTML = TRASH_ICON;
  remove.append(trash);

  const arrow = createElement('span', 'tile__arrow');
  arrow.setAttribute('aria-hidden', 'true');
  arrow.append(createElement('span', 'tile__arrow-icon', '↗'));
  actions.append(edit, remove);
  footer.append(actions, arrow);

  content.append(top, body, footer);
  tile.append(link, content);
  return tile;
}

export function renderNotice(container, title, detail) {
  const notice = createElement('div', 'notice');
  notice.append(createElement('strong', '', title), createElement('span', '', detail));
  container.replaceChildren(notice);
}
