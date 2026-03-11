# Ticketing MVP

MVP платформа продажи билетов на мероприятия.

## Что входит

- FastAPI admin/public API
- aiogram v3 bot
- PostgreSQL + SQLAlchemy async
- Alembic migrations
- ручная СБП оплата с загрузкой скриншота
- ручная отправка билетов через Telegram или Email
- Excel экспорт
- фоновый worker для снятия истекших резервов

## Быстрый старт

```bash
cp .env.example .env
docker compose up --build
```

API: `http://localhost:8000`  
Admin pages: `http://localhost:8000/admin/login`

## Важные ограничения MVP

- Только СБП
- Только русский язык
- Только RUB
- Билеты отправляются менеджером вручную
- PDF не распределяются автоматически
