# Étape de build : dépendances installées dans un préfixe séparé
FROM python:3.12-slim AS build

WORKDIR /build
COPY requirements.txt .
# setuptools fournit pkg_resources, utilisé par gunicorn 20.x
RUN pip install --no-cache-dir --prefix=/install "setuptools<81" -r requirements.txt


# Étape finale : seulement le runtime et le code
FROM python:3.12-slim

# Mise à jour des paquets système de l'image de base (correctifs de sécurité Debian)
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# Utilisateur non root, UID non nul
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin appuser \
    && mkdir -p /data \
    && chown 10001:10001 /data

COPY --from=build /install /usr/local

WORKDIR /app
COPY . .

ENV NEXANOTES_DB=/data/nexanotes.db
USER 10001
EXPOSE 5000
CMD ["gunicorn", "-b", "0.0.0.0:5000", "wsgi:app"]
