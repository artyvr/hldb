function directHost(service) {
  return service.host || service.ip || service.address || '';
}

function normalizePath(path) {
  const value = String(path || '').trim();
  if (!value || value === '/') return '/';
  return value.startsWith('/') ? value : `/${value}`;
}

export function serviceUrl(service) {
  if (service.url) return service.url;

  const host = directHost(service);
  if (!host) return '#';

  const scheme = service.scheme || 'http';
  const port = service.port ? `:${service.port}` : '';
  return `${scheme}://${host}${port}${normalizePath(service.path)}`;
}

export function serviceHost(service) {
  const host = directHost(service);
  if (host) return host;

  try {
    return new URL(service.url).hostname;
  } catch (error) {
    return '';
  }
}

export function serviceAddress(service) {
  const host = directHost(service);
  if (host) {
    return `${host}${service.port ? `:${service.port}` : ''}`;
  }

  try {
    return new URL(service.url).host;
  } catch (error) {
    return '—';
  }
}
