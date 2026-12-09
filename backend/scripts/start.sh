#!/bin/sh
# Render (немесе кез келген Docker хостинг) үшін іске қосу скрипті
set -e
if [ -z "$DATABASE_URL" ]; then
  echo "ҚАТЕ: DATABASE_URL орнатылмаған. Render → Environment бөліміне Neon/PostgreSQL қосылу жолын қосыңыз." >&2
  exit 1
fi
alembic upgrade head
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers --forwarded-allow-ips='*'
