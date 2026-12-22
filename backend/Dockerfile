FROM python:3.13-slim

ARG VERSION=0.0.0

ENV APP_VERSION=${VERSION}

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY --chmod=755 docker-entrypoint.sh /usr/local/bin/kochwiki-entrypoint
COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app

EXPOSE 8080

ENTRYPOINT ["/usr/local/bin/kochwiki-entrypoint"]
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8080"]
