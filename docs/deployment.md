# Развёртывание

## Требования

Сервер с Docker и Docker Compose, доменное имя и сертификат (например, Let's Encrypt).

## Шаги

1. Склонировать репозиторий.
2. `cp .env.example .env`, заполнить `DJANGO_SECRET_KEY` и `POSTGRES_PASSWORD`.
3. Для работы за прокси с HTTPS включить `DJANGO_COOKIE_SECURE=1`, `DJANGO_BEHIND_TLS_PROXY=1`,
   указать домен в `DJANGO_ALLOWED_HOSTS` и `DJANGO_CSRF_TRUSTED_ORIGINS`.
4. `docker compose up -d --build`.
5. Создать администратора: `docker compose exec backend python manage.py createsuperuser`.
6. Создать пользователей с ролями через `/api/users/` или административную панель.

Демо-данные (`seed_demo`) на рабочем сервере запускать не нужно.

## Обратный прокси

Контейнер приложения слушает только `127.0.0.1:8000`. Публичный доступ нужно давать через
прокси (nginx, Caddy), который принимает HTTPS и передаёт заголовок `X-Forwarded-Proto`.

Пример для nginx:

```nginx
server {
    listen 443 ssl;
    server_name strategy.example.ru;
    # ssl_certificate и ssl_certificate_key — по вашей конфигурации

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $remote_addr;
    }
}
```

## Резервное копирование

Правило «3-2-1»: три копии, два носителя, одна вне основной площадки.
Минимальная ежедневная копия базы:

```bash
docker compose exec -T db pg_dump -U strategy strategy | gzip > backup_$(date +%F).sql.gz
```

Восстановление нужно проверять на отдельной базе, иначе копия остаётся непроверенной:

```bash
gunzip -c backup_ГГГГ-ММ-ДД.sql.gz | docker compose exec -T db psql -U strategy -d strategy_restore
```

Автоматическое резервное копирование и архивирование журнала транзакций в проект не входят.

## Обновление

```bash
git pull
docker compose up -d --build
```

Миграции применяются при старте контейнера.
