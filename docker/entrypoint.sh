#!/bin/sh
set -eu

cd /root/src
PATH="/root/src/.venv/bin:$PATH"
export PATH

if [ "$#" -gt 0 ]; then
  exec "$@"
fi

alembic upgrade head
exec uvicorn --host 0.0.0.0 --port 8000 app.main:app
