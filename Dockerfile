FROM python:3.13-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends libpq5 tzdata \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --system --uid 10001 --create-home app

WORKDIR /srv/app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

ENV PYTHONUNBUFFERED=1 APP_ENV=production UPLOAD_DIR=/tmp/uploads
ENTRYPOINT ["sh", "/srv/app/docker-entrypoint.sh"]
CMD ["sh", "-c", "python3 manage.py migrate && { [ -z \"$ADMIN_EMAIL\" ] || [ -z \"$ADMIN_PASSWORD\" ] || python3 manage.py create-admin \"$ADMIN_EMAIL\" --name \"${ADMIN_NAME:-Owner}\"; } && exec gunicorn --bind 0.0.0.0:${PORT:-10000} --workers 2 --threads 4 --timeout 120 --access-logfile - wsgi:app"]
