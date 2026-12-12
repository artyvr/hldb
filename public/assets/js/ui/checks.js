import { api } from '../api.js';
import { CHECK_TIMEOUT } from '../config.js';
import { t } from '../i18n/index.js';
import { state } from '../state.js';
import { serviceHost, serviceUrl } from '../utils/service.js';
import { setStatus } from './status.js';

export function runChecks(tiles, services, onComplete) {
  if (state.checkController) state.checkController.abort();

  const controller = new AbortController();
  state.checkController = controller;
  const generation = ++state.checkGeneration;

  tiles.forEach((tile) => {
    setStatus(tile, 'http', 'checking');
    setStatus(tile, 'ping', 'checking');
  });

  const jobs = services.flatMap((service, index) => [
    checkHttp(service, tiles[index], controller.signal),
    checkPing(service, tiles[index], controller.signal),
  ]);

  Promise.allSettled(jobs).then(() => {
    if (generation !== state.checkGeneration) return;
    state.checkController = null;
    if (onComplete) onComplete();
  });
}

async function checkHttp(service, tile, signal) {
  if (!tile) return;

  const url = service.checkUrl || serviceUrl(service);
  if (url === '#') {
    setStatus(tile, 'http', 'offline', t('status.noAddress'));
    return;
  }

  const timeout = new AbortController();
  const abortTimeout = () => timeout.abort();
  if (signal.aborted) timeout.abort();
  else signal.addEventListener('abort', abortTimeout, { once: true });

  const timer = setTimeout(abortTimeout, CHECK_TIMEOUT);
  try {
    await fetch(url, { mode: 'no-cors', cache: 'no-store', signal: timeout.signal });
    if (!signal.aborted) setStatus(tile, 'http', 'online');
  } catch (error) {
    if (!signal.aborted) setStatus(tile, 'http', 'offline');
  } finally {
    clearTimeout(timer);
    signal.removeEventListener('abort', abortTimeout);
  }
}

async function checkPing(service, tile, signal) {
  if (!tile) return;

  const host = serviceHost(service);
  if (!host) {
    setStatus(tile, 'ping', 'offline', t('status.noAddress'));
    return;
  }

  try {
    const result = await api.ping(host, signal);
    if (signal.aborted) return;

    if (result.ok) {
      const rtt = Number(result.rtt_ms);
      const detail = Number.isFinite(rtt)
        ? t('status.ms', { value: Math.round(rtt * 10) / 10 })
        : undefined;
      setStatus(tile, 'ping', 'online', detail);
    } else {
      setStatus(tile, 'ping', 'offline', t('status.noResponse'));
    }
  } catch (error) {
    if (!signal.aborted) setStatus(tile, 'ping', 'offline', t('status.error'));
  }
}
