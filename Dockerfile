# ---- Étape 1 : build -------------------------------------------------------
# Installe les dépendances dans /install ; seul ce résultat est copié ensuite.
FROM python:3.12-slim AS build

WORKDIR /src
# Dépendances d'abord (couche mise en cache tant que requirements.txt ne change pas)
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---- Étape 2 : image finale ------------------------------------------------
FROM python:3.12-slim

# Version de l'application, passée au build et exposée par /health
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION} \
    VINCITASKS_DB=/tmp/vincitasks.db \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Correctifs de sécurité Debian de l'image de base (ex. CVE-2026-124851 sur libzstd1),
# puis utilisateur non root dédié (UID 10001)
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin vincitasks

# Dépendances issues de l'étape build, puis le code
COPY --from=build /install /usr/local
WORKDIR /app
COPY app/ ./app/
COPY wsgi.py .

USER 10001

EXPOSE 8000

# Vérifie que l'API répond (pas de curl dans l'image slim : on utilise Python)
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=2)" || exit 1

CMD ["gunicorn", "-b", "0.0.0.0:8000", "wsgi:app"]
