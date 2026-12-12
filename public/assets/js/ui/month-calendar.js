import { getLocaleCode, t } from '../i18n/index.js';
import {
  addDays,
  cachedFormatter,
  capitalize,
  dateKey,
  dayOfYear,
  daysInMonth,
  daysInYear,
  isoWeek,
  parseDateKey,
  startOfDay,
  startOfMonth,
  weekStart,
} from '../utils/dates.js';
import { byId, createElement } from '../utils/dom.js';

export class MonthCalendar {
  constructor() {
    this.dialog = byId('calendar-dialog');
    this.title = byId('calendar-month-title');
    this.weekdays = byId('calendar-weekdays');
    this.grid = byId('calendar-grid');
    this.detail = byId('calendar-detail');
    this.previous = byId('calendar-prev');
    this.next = byId('calendar-next');
    this.todayButton = byId('calendar-today');

    this.today = startOfDay(new Date());
    this.selected = this.today;
    this.view = startOfMonth(this.today);

    this.dialog.querySelectorAll('[data-calendar-close]').forEach((button) => {
      button.addEventListener('click', () => this.close());
    });
    this.dialog.addEventListener('click', (event) => {
      if (event.target === this.dialog) this.close();
    });

    this.previous.addEventListener('click', () => this.shiftMonth(-1));
    this.next.addEventListener('click', () => this.shiftMonth(1));
    this.todayButton.addEventListener('click', () => this.goToToday());

    this.grid.addEventListener('click', (event) => {
      const button = event.target.closest('[data-date]');
      if (!button) return;
      this.selectDate(parseDateKey(button.dataset.date));
    });
    this.grid.addEventListener('keydown', (event) => this.handleGridKey(event));
  }

  open() {
    this.today = startOfDay(new Date());
    this.selected = this.today;
    this.view = startOfMonth(this.today);
    this.render();

    if (!this.dialog.open) this.dialog.showModal();
    requestAnimationFrame(() => this.focusSelected());
  }

  close() {
    if (this.dialog.open) this.dialog.close();
  }

  retranslate() {
    if (!this.dialog.open) return;
    this.today = startOfDay(new Date());
    this.render();
    this.focusSelected();
  }

  render() {
    const locale = getLocaleCode();
    const firstDay = weekStart(locale);

    this.title.textContent = monthYearLabel(this.view, locale);
    this.renderWeekdays(locale, firstDay);
    this.renderGrid(locale, firstDay);
    this.renderDetail(locale);
  }

  renderWeekdays(locale, firstDay) {
    const sunday = new Date(2024, 0, 7);
    const fragment = document.createDocumentFragment();

    for (let index = 0; index < 7; index += 1) {
      const weekday = (firstDay + index) % 7;
      const date = addDays(sunday, weekday);
      fragment.append(createElement(
        'span',
        'month-calendar__weekday',
        formatWith(locale, 'weekdayShort', { weekday: 'short' }, date),
      ));
    }

    this.weekdays.replaceChildren(fragment);
  }

  renderGrid(locale, firstDay) {
    const first = startOfMonth(this.view);
    const offset = (first.getDay() - firstDay + 7) % 7;
    const start = addDays(first, -offset);
    const totalDays = daysInMonth(this.view);
    const cells = Math.ceil((offset + totalDays) / 7) * 7;
    const selectedKey = dateKey(this.selected);
    const todayKey = dateKey(this.today);
    const fragment = document.createDocumentFragment();

    for (let index = 0; index < cells; index += 1) {
      const date = addDays(start, index);
      const key = dateKey(date);
      const button = document.createElement('button');

      button.type = 'button';
      button.className = 'month-calendar__day';
      button.dataset.date = key;
      button.tabIndex = key === selectedKey ? 0 : -1;
      button.setAttribute('aria-label', dayLabel(date, locale, key === todayKey));

      if (date.getMonth() !== this.view.getMonth()) {
        button.classList.add('is-outside');
      }
      if (key === todayKey) {
        button.classList.add('is-today');
        button.setAttribute('aria-current', 'date');
      }
      if (key === selectedKey) {
        button.classList.add('is-selected');
      }

      button.append(createElement('span', 'month-calendar__day-num', String(date.getDate())));
      fragment.append(button);
    }

    this.grid.replaceChildren(fragment);
  }

  renderDetail(locale) {
    const date = this.selected;
    const isToday = dateKey(date) === dateKey(this.today);
    const totalDays = daysInMonth(date);
    const fragment = document.createDocumentFragment();

    const dateBox = createElement('div', 'month-detail__date');
    const caption = createElement('div', 'month-detail__caption');
    const captionRow = createElement('div', 'month-detail__caption-row');
    captionRow.append(createElement(
      'strong',
      '',
      capitalize(formatWith(locale, 'weekdayLong', { weekday: 'long' }, date)),
    ));
    if (isToday) {
      captionRow.append(createElement('span', 'month-detail__badge', t('calendar.today')));
    }
    caption.append(
      captionRow,
      createElement('span', '', formatWith(
        locale,
        'dateLong',
        { day: 'numeric', month: 'long', year: 'numeric' },
        date,
      )),
    );
    dateBox.append(
      createElement('span', 'month-detail__number', String(date.getDate())),
      caption,
    );

    const stats = createElement('dl', 'month-detail__stats');
    stats.append(
      detailStat(t('calendar.month.week'), String(isoWeek(date))),
      detailStat(
        t('calendar.month.dayOfYear'),
        `${dayOfYear(date)} / ${daysInYear(date)}`,
      ),
      detailStat(t('calendar.month.daysInMonth'), String(totalDays)),
      detailStat(t('calendar.month.daysLeft'), String(totalDays - date.getDate())),
    );

    fragment.append(dateBox, stats);
    this.detail.replaceChildren(fragment);
  }

  selectDate(date, { focus = false } = {}) {
    this.selected = startOfDay(date);
    this.view = startOfMonth(this.selected);
    this.render();
    if (focus) this.focusSelected();
  }

  shiftMonth(delta, { focus = false } = {}) {
    const day = this.selected.getDate();
    const target = new Date(this.view.getFullYear(), this.view.getMonth() + delta, 1);
    const maxDay = daysInMonth(target);

    this.selected = new Date(target.getFullYear(), target.getMonth(), Math.min(day, maxDay));
    this.view = target;
    this.render();
    if (focus) this.focusSelected();
  }

  goToToday() {
    this.today = startOfDay(new Date());
    this.selected = this.today;
    this.view = startOfMonth(this.today);
    this.render();
    this.focusSelected();
  }

  handleGridKey(event) {
    const button = event.target.closest('[data-date]');
    if (!button) return;

    const current = parseDateKey(button.dataset.date);
    let next = null;

    if (event.key === 'ArrowLeft') next = addDays(current, -1);
    else if (event.key === 'ArrowRight') next = addDays(current, 1);
    else if (event.key === 'ArrowUp') next = addDays(current, -7);
    else if (event.key === 'ArrowDown') next = addDays(current, 7);
    else if (event.key === 'PageUp') {
      event.preventDefault();
      this.shiftMonth(-1, { focus: true });
      return;
    } else if (event.key === 'PageDown') {
      event.preventDefault();
      this.shiftMonth(1, { focus: true });
      return;
    } else {
      return;
    }

    event.preventDefault();
    this.selectDate(next, { focus: true });
  }

  focusSelected() {
    requestAnimationFrame(() => {
      const button = this.grid.querySelector(`[data-date="${dateKey(this.selected)}"]`);
      if (button) button.focus();
    });
  }
}

function detailStat(label, value) {
  const item = createElement('div', 'month-detail__stat');
  item.append(
    createElement('dt', '', label),
    createElement('dd', '', value),
  );
  return item;
}

function dayLabel(date, locale, isToday) {
  const label = formatWith(
    locale,
    'fullDate',
    { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' },
    date,
  );
  return isToday ? `${t('calendar.today')}, ${label}` : label;
}

function monthYearLabel(date, locale) {
  const month = formatWith(locale, 'monthLong', { month: 'long' }, date);
  return `${capitalize(month)} ${date.getFullYear()}`;
}

function formatWith(locale, kind, options, date) {
  return cachedFormatter(locale, kind, options).format(date);
}
