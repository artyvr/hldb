import { getLocaleCode, t } from '../i18n/index.js';
import {
  addDays,
  cachedFormatter,
  dateKey,
  dayNumber,
  startOfDay,
} from '../utils/dates.js';
import { createElement } from '../utils/dom.js';

const CHECK_INTERVAL_MS = 30 * 1000;
const SHIFT_DURATION_MS = 520;
const MAX_DAYS = 9;
const SAFETY_GAP = 6;
let measureElement = null;

export function createCalendar(root, { onOpen } = {}) {
  if (!root) return null;

  const track = root.querySelector('.calendar__track');
  if (!track) return null;

  let today = startOfDay(new Date());
  let dayCount = 0;
  let lastWidth = 0;
  let shiftTimer = 0;
  let resizeFrame = 0;
  let started = false;

  function render() {
    const width = root.clientWidth || window.innerWidth;
    const locale = getLocaleCode();
    const required = requiredDayWidth(locale, today);
    const count = fitDayCount(width, required);
    const half = Math.floor(count / 2);
    const fragment = document.createDocumentFragment();

    dayCount = count;
    lastWidth = width;
    root.classList.toggle('calendar--tight', width < count * (required + SAFETY_GAP));

    for (let offset = -half; offset <= half; offset += 1) {
      fragment.append(renderDay(addDays(today, offset), offset === 0, locale));
    }

    track.replaceChildren(fragment);
    track.style.setProperty('--calendar-count', String(count));
    resetTransform();
  }

  function resetTransform() {
    track.style.transition = 'none';
    track.style.transform = 'translateX(0)';
    // Принудительно фиксируем сброс, чтобы следующая прокрутка шла анимацией.
    void track.offsetWidth;
    track.style.removeProperty('transition');
    track.style.removeProperty('transform');
  }

  function shift(nextToday, direction) {
    if (shiftTimer) return;

    const count = dayCount || MAX_DAYS;
    const distance = direction > 0 ? -100 / count : 100 / count;

    track.style.transition = 'transform .5s var(--ease)';
    track.style.transform = `translateX(${distance}%)`;

    shiftTimer = window.setTimeout(() => {
      shiftTimer = 0;
      today = nextToday;
      render();
    }, SHIFT_DURATION_MS);
  }

  function checkDate() {
    const now = startOfDay(new Date());
    const difference = dayNumber(now) - dayNumber(today);

    if (!difference) return;

    if (Math.abs(difference) === 1) {
      shift(now, Math.sign(difference));
      return;
    }

    cancelShift();
    today = now;
    render();
  }

  function cancelShift() {
    if (!shiftTimer) return;
    window.clearTimeout(shiftTimer);
    shiftTimer = 0;
  }

  function handleResize() {
    if (resizeFrame) return;
    resizeFrame = window.requestAnimationFrame(() => {
      resizeFrame = 0;
      const width = root.clientWidth || window.innerWidth;
      if (width === lastWidth) return;
      cancelShift();
      today = startOfDay(new Date());
      render();
    });
  }

  return {
    start() {
      if (started) return;
      started = true;
      render();

      if (onOpen) {
        track.addEventListener('click', (event) => {
          if (event.target.closest('.calendar__day--today')) onOpen();
        });
      }

      window.setInterval(checkDate, CHECK_INTERVAL_MS);
      document.addEventListener('visibilitychange', () => {
        if (!document.hidden) checkDate();
      });
      window.addEventListener('resize', handleResize, { passive: true });

      if (typeof ResizeObserver === 'function') {
        const observer = new ResizeObserver(handleResize);
        observer.observe(root);
      }
    },

    retranslate() {
      cancelShift();
      today = startOfDay(new Date());
      render();
    },
  };
}

function renderDay(date, isToday, locale) {
  const parts = dateParts(date, locale);
  const label = fullDate(date, locale);
  const element = document.createElement(isToday ? 'button' : 'time');
  element.className = 'calendar__day';
  element.title = isToday
    ? `${t('calendar.today')} · ${label} — ${t('calendar.open')}`
    : label;
  element.setAttribute(
    'aria-label',
    isToday
      ? `${t('calendar.today')}, ${label}. ${t('calendar.open')}`
      : label,
  );

  if (isToday) {
    element.type = 'button';
    element.classList.add('calendar__day--today');
    element.setAttribute('aria-current', 'date');
    element.setAttribute('aria-haspopup', 'dialog');
  } else {
    element.dateTime = dateKey(date);
  }

  element.append(...createDayContent(parts));

  return element;
}

function createDayContent(parts) {
  return [
    createElement('span', 'calendar__weekday', parts.weekday),
    createElement('span', 'calendar__day-num', parts.day),
    createElement('span', 'calendar__month', parts.month),
  ];
}

function fitDayCount(width, required) {
  const needed = required + SAFETY_GAP;
  const candidates = [9, 7, 5, 3];

  for (const count of candidates) {
    if (width >= count * needed) return count;
  }

  return 3;
}

function requiredDayWidth(locale, baseDate) {
  if (!measureElement) {
    measureElement = createElement('span', 'calendar__day calendar__day--measure');
    measureElement.setAttribute('aria-hidden', 'true');
    document.body.append(measureElement);
  }

  const half = Math.floor(MAX_DAYS / 2);
  let widest = 0;

  for (let offset = -half; offset <= half; offset += 1) {
    const parts = dateParts(addDays(baseDate, offset), locale);
    measureElement.replaceChildren(...createDayContent(parts));
    widest = Math.max(widest, measureElement.getBoundingClientRect().width);
  }

  return widest;
}

function dateParts(date, locale) {
  const parts = dayFormatter(locale).formatToParts(date);
  const values = {};
  parts.forEach((part) => {
    if (part.type === 'weekday' || part.type === 'day' || part.type === 'month') {
      values[part.type] = part.value;
    }
  });
  return {
    weekday: values.weekday || '',
    day: values.day || String(date.getDate()),
    month: values.month || '',
  };
}

function fullDate(date, locale) {
  return fullFormatter(locale).format(date);
}

function dayFormatter(locale) {
  return cachedFormatter(locale, 'day', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  });
}

function fullFormatter(locale) {
  return cachedFormatter(locale, 'full', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  });
}
