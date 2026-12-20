# mortgage-ai-assistant

Каркас проекта для ипотечного AI-ассистента: FastAPI, PostgreSQL 18 (образ `pgvector/pgvector:pg18`), Temporal в отдельном профиле Compose, идемпотентные миграции Alembic, пул соединений и разделение ролей БД.

## Окружение

Используется существующее conda-окружение `hexlet` с Python 3.12. `uv` не требуется.

```bash
conda activate hexlet
python -m pip install -e ".[dev]"
```

## Настройка

Скопируйте `.env.example` в `.env` и заполните значения. Пример dev-конфигурации:

```dotenv
POSTGRES_DB=mortgage
POSTGRES_USER=mortgage_admin
POSTGRES_PASSWORD=mortgage_admin
PG_PORT=5432
ADMIN_DATABASE_URL=postgresql://mortgage_admin:mortgage_admin@localhost:5432/mortgage
DATABASE_URL=postgresql://mortgage_app:mortgage_app@localhost:5432/mortgage
DB_POOL_MIN_SIZE=1
DB_POOL_MAX_SIZE=10
LOG_LEVEL=INFO
TEMPORAL_HOST=localhost:7233
TEMPORAL_TASK_QUEUE=mortgage-queue
```

`POSTGRES_*` и `ADMIN_DATABASE_URL` должны совпадать. При смене `PG_PORT` поправьте порт в обоих URL.

## Запуск

```bash
docker compose up -d
python -m app.scripts.bootstrap_db
python -m alembic upgrade head
python -m app.seeds.test_loans
python -m pytest
python -m uvicorn app.main:app --reload --port 8000
```

Если установлен `make`, те же шаги доступны так:

```bash
make infra
make bootstrap-db
make migrate
make seed-test
make test
make api
```

`make test` автоматически выполняет bootstrap, миграции, вставку тестовых кредитов и `pytest`.

Проверка API:

```bash
curl http://localhost:8000/health/live
curl http://localhost:8000/health/ready
```

Temporal запускается отдельным профилем:

```bash
docker compose --profile temporal up -d
```

Веб-интерфейс Temporal: `http://localhost:8233`.

При смене образа Postgres, имени БД или ролей старый dev-volume нужно пересоздать:

```bash
docker compose down -v
```

## Роли БД

- `mortgage_admin` — владелец базы и объектов схемы. От его имени выполняются bootstrap ролей и миграции Alembic (`ADMIN_DATABASE_URL`).
- `mortgage_app` — ограниченная роль приложения (`DATABASE_URL`). Не является владельцем таблиц и не может выполнять DDL.

Bootstrap ролей идемпотентен, миграции не применяются повторно. Тестовые кредиты вставляются отдельно от миграций командой `seed-test`.

## Структура

```text
app/
├── main.py                 # сборка FastAPI и lifespan пула
├── core/                   # настройки, логирование, пул соединений
├── domain/                 # чистые функции: деньги, даты, график, калькулятор
├── repositories/           # только SQL
├── services/               # сценарии и связывание слоёв
├── routers/                # HTTP: /health/live и /health/ready
├── scripts/bootstrap_db.py # создание роли mortgage_app
└── seeds/test_loans.py     # 5 тестовых кредитов

migrations/                 # Alembic и миграция таблицы loans
tests/
├── domain/                 # юнит-тесты чистых функций
└── integration/            # БД, роли, миграции, сиды, health
```

Зависимости направлены только вниз: `routers -> services -> domain/repositories -> core`. Домен не импортирует инфраструктуру, SQL находится в репозиториях, миграциях и bootstrap-скрипте.

## Калькулятор

Все расчёты выполняются в целых минимальных единицах (копейках), ставка — в базисных пунктах. Единственная точка округления — `round_half_up` в `app/domain/money.py`.

`build_schedule` поддерживает:

- аннуитетный график;
- досрочные погашения с уменьшением срока (`reduce_term`) или платежа (`reduce_payment`);
- несколько досрочных погашений;
- смену дня месяца для ближайшего и всех последующих платежей с прижатием к последнему дню короткого месяца;
- нулевую ставку и точное закрытие остатка последним платежом.
