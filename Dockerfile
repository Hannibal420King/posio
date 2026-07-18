FROM python:3.12.3-slim-bookworm AS app

LABEL org.opencontainers.image.source="https://github.com/Hannibal420King/posio" \
      org.opencontainers.image.licenses="MIT"

WORKDIR /app

ARG UID=1000
ARG GID=1000

RUN apt-get update \
  && apt-get upgrade -y \
  && apt-get install -y --no-install-recommends libsqlite3-mod-spatialite binutils libproj-dev gdal-bin nginx \
  && rm -rf /var/lib/apt/lists/* /usr/share/doc /usr/share/man \
  && apt-get clean \
  && groupadd -g "${GID}" python \
  && useradd --create-home --no-log-init -u "${UID}" -g "${GID}" python \
  && mkdir -p /app/db /app/staticfiles \
  && chown python:python -R /app

USER python


COPY --chown=python:python requirements.txt ./

RUN pip install --no-warn-script-location --no-cache-dir --user \
-r requirements.txt

ENV PYTHONUNBUFFERED="true" \
PYTHONPATH="." \
PATH="${PATH}:/home/python/.local/bin" \
USER="python" \
STATIC_ROOT="/app/staticfiles"

COPY --chown=python:python . .
RUN python manage.py collectstatic --noinput

EXPOSE 8000 8080

STOPSIGNAL SIGTERM

ENTRYPOINT ["python", "vortex/entrypoint.py"]
CMD ["web"]
