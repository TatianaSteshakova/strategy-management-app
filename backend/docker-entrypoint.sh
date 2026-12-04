#!/bin/sh
set -e

# применяем миграции при каждом старте; для одной копии приложения этого достаточно
python manage.py migrate --noinput

exec "$@"
