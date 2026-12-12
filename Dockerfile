# Компактный образ HLDB: Python 3 + стандартная библиотека, без pip-пакетов.
FROM python:3.13-alpine

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HLDB_INSTALL_DIR=/app \
    HLDB_CONFIG=/app/config/variables.env

WORKDIR /app

# .dockerignore исключает тесты, документацию, bare-metal скрипты и данные.
COPY . .
RUN mkdir -p data logs run backups public/icons \
    && chmod 0755 docker-entrypoint.sh

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:80/api/health', timeout=3)" || exit 1

ENTRYPOINT ["/app/docker-entrypoint.sh"]
CMD ["python3", "-m", "hldb"]
