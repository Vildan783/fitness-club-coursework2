# Практические работы по дисциплине «Интернет-технологии»

Три практики: REST API на FastAPI, схема PostgreSQL через SQLAlchemy 2 и Alembic, запуск в Docker Compose. Предметная область — фитнес-клуб: клиенты, тренеры, залы, групповые занятия и записи.

Стек API — FastAPI, Pydantic, синхронный SQLAlchemy 2, Alembic и PostgreSQL 16. Схема базы хранится только в миграциях. Docker Compose поднимает API и базу одной командой: ждёт, пока PostgreSQL станет `healthy`, применяет `alembic upgrade head` и только потом запускает Uvicorn.

В корне репозитория также лежит консольная игра «Точность подхода» — отдельная практика по логированию. К API она не относится.

## Запуск через Docker Compose

Нужен Docker с поддержкой Compose. Python и PostgreSQL на компьютер ставить не нужно.

```bash
cp .env.example .env
docker compose up --build
```

Файл `.env` в Git не входит. Для локальной учёбы в примере стоят простые значения `fitness`. Рабочий пароль нельзя коммитить и нельзя прописывать в Dockerfile.

После старта:

- Swagger UI: http://localhost:8000/docs
- OpenAPI: http://localhost:8000/openapi.json
- проверка базы: http://localhost:8000/health

`GET /health` выполняет `SELECT 1`. Если база недоступна, ответ будет `503`, а не заранее заготовленный «успех».

Фоновый запуск и логи:

```bash
docker compose up --build -d
docker compose logs -f api
curl http://localhost:8000/health
```

Порт на хосте меняется переменной `API_PORT` (внутри контейнера API всегда слушает `0.0.0.0:8000`).

Остановка с сохранением данных:

```bash
docker compose down
```

Полный сброс базы вместе с томом `pgdata`:

```bash
docker compose down -v
```

`-v` нужен только когда локальные данные действительно пора удалить. Обычный `docker compose down` том не трогает: после нового `docker compose up` клиенты, занятия и записи остаются на месте.

## Переменные окружения

Пример лежит в `.env.example`:

```dotenv
POSTGRES_USER=fitness
POSTGRES_PASSWORD=fitness
POSTGRES_DB=fitness
DATABASE_URL=postgresql+psycopg2://fitness:fitness@db:5432/fitness
```

`db` в адресе — имя сервиса Compose, а не `localhost`. Внутри контейнера API `localhost` означает сам контейнер API, поэтому так база не видна. Проброс порта PostgreSQL наружу не нужен: сервис `api` ходит в `db` по сети Compose.

Если меняете пользователя, пароль или имя базы, обновите и `DATABASE_URL`, иначе контейнеры разойдутся в учётных данных. Настройки приложения читает pydantic-settings из окружения и из файла `.env`.

## Ресурсы API

У каждого ресурса пять операций. Схемы создания, частичного изменения и ответа разделены: клиент не присылает `id` и `created_at`, в `PATCH` все поля необязательны, в ответ попадают только поля `*Read`.

| Действие | Метод и путь | Успех |
| --- | --- | --- |
| Список | `GET /v1/members` | 200 |
| Одна запись | `GET /v1/members/{member_id}` | 200 |
| Создать | `POST /v1/members` | 201 |
| Частично изменить | `PATCH /v1/members/{member_id}` | 200 |
| Удалить | `DELETE /v1/members/{member_id}` | 204 |

Те же операции есть у `/v1/trainers`, `/v1/halls`, `/v1/workouts` и `/v1/bookings`.

| Код | Когда |
| --- | --- |
| 404 | нет клиента, тренера, зала, занятия или записи с таким id |
| 409 | дубликат уникального поля, чужой внешний ключ, запрет `RESTRICT` или правило клуба (мест нет, занятие не запланировано, вместимость не сходится с залом) |
| 422 | тело или query-параметр не прошли проверку Pydantic |

Текст исключения PostgreSQL клиенту не отдаётся. После `IntegrityError` сессия откатывается, в ответ уходит только `{"detail": "Нарушено ограничение целостности данных"}`.

Фильтры передаются query-параметрами:

| Список | Параметры |
| --- | --- |
| `GET /v1/workouts` | `hall_id`, `trainer_id`, `status` (`scheduled`, `cancelled`, `completed`) |
| `GET /v1/bookings` | `workout_id`, `member_id` |

Пример: `GET /v1/workouts?hall_id=1&status=scheduled`.

### Примеры curl

```bash
curl http://localhost:8000/health

curl -X POST http://localhost:8000/v1/members \
  -H 'Content-Type: application/json' \
  -d '{"full_name":"Анна Смирнова","email":"anna@example.com","phone":"79001112233"}'

curl -X POST http://localhost:8000/v1/trainers \
  -H 'Content-Type: application/json' \
  -d '{"full_name":"Мария Соколова","email":"maria@example.com","specialization":"йога"}'

curl -X POST http://localhost:8000/v1/halls \
  -H 'Content-Type: application/json' \
  -d '{"name":"Большой зал","capacity":20,"description":"Свободные веса"}'

curl -X POST http://localhost:8000/v1/workouts \
  -H 'Content-Type: application/json' \
  -d '{"hall_id":1,"trainer_id":1,"title":"Утренняя йога","starts_at":"2026-06-01T10:00:00Z","duration_minutes":60,"capacity":12}'

curl -X POST http://localhost:8000/v1/bookings \
  -H 'Content-Type: application/json' \
  -d '{"workout_id":1,"member_id":1}'

curl 'http://localhost:8000/v1/workouts?status=scheduled'
curl -X PATCH http://localhost:8000/v1/members/1 \
  -H 'Content-Type: application/json' \
  -d '{"phone":null}'
curl -X DELETE http://localhost:8000/v1/bookings/1
```

`PATCH` меняет только присланные поля. Поле, которого нет в JSON, остаётся как было. Явный `null` у необязательного поля очищает его, а у обязательного даёт `422`.

## Модель данных

Пять таблиц. Независимые сущности — клиенты, тренеры и залы. Занятие ссылается на зал и тренера. Запись ссылается на занятие и клиента.

| Таблица | Смысл | Обязательные поля | Уникальность |
| --- | --- | --- | --- |
| `members` | клиент | `full_name`, `email` | `email` |
| `trainers` | тренер | `full_name`, `email`, `specialization` | `email` |
| `halls` | зал | `name`, `capacity > 0` | `name` |
| `workouts` | групповое занятие | зал, название, начало, длительность, вместимость, статус | — |
| `bookings` | запись клиента | занятие и клиент | пара `(workout_id, member_id)` |

У всех таблиц есть суррогатный `id` и `created_at` со значением `now()` на стороне базы. У занятия статус по умолчанию `scheduled`. Допустимые статусы в базе: `scheduled`, `cancelled`, `completed`. Телефон клиента и описание зала или занятия могут быть пустыми. Тренер у занятия тоже может отсутствовать.

Правила клуба поверх ограничений базы:

- вместимость занятия не больше вместимости зала;
- вместимость зала нельзя опустить ниже уже назначенного занятия;
- вместимость занятия нельзя опустить ниже числа текущих записей;
- записаться можно только на занятие в статусе `scheduled` и только пока есть свободные места.

## Внешние ключи

Связь описана и колонкой `ForeignKey`, и `relationship()`. Навигация в Python не заменяет внешний ключ: правило удаления задаёт база. У коллекций стоит `passive_deletes`, поэтому ORM не затирает ключи сам, а отдаёт решение PostgreSQL.

| Связь | `ON DELETE` | Что происходит |
| --- | --- | --- |
| `workouts.hall_id → halls.id` | `RESTRICT` | зал с занятиями удалить нельзя |
| `workouts.trainer_id → trainers.id` | `SET NULL` | тренер удаляется, занятие остаётся без тренера |
| `bookings.workout_id → workouts.id` | `CASCADE` | удаление занятия удаляет его записи |
| `bookings.member_id → members.id` | `RESTRICT` | клиента с записями удалить нельзя |

`trainer_id` допускает `NULL`, иначе `SET NULL` был бы невозможен. Чтобы снять зал или клиента, сначала удаляют зависимые занятия или записи.

## Миграции

Каталог `alembic/` — единственный источник схемы. Приложение не вызывает `Base.metadata.create_all()`.

`alembic/env.py` берёт `DATABASE_URL` из настроек и импортирует модели, чтобы метаданные не оказались пустыми. Начальная ревизия `0001` проверена вручную: сначала `members`, `trainers`, `halls`, затем `workouts`, последней `bookings`. В `downgrade()` таблицы удаляются в обратном порядке.

Команды из корня репозитория, когда база уже доступна:

```bash
alembic current
alembic history
alembic upgrade head
alembic downgrade -1
alembic downgrade base
```

Внутри уже запущенного Compose:

```bash
docker compose exec api alembic current
docker compose exec api alembic downgrade base
docker compose exec api alembic upgrade head
```

Проверка на учебной базе, где нет нужных данных:

```bash
alembic upgrade head
alembic downgrade base
alembic upgrade head
```

Повторный `upgrade head` ничего не создаёт заново. После отката до `base` пяти таблиц приложения нет, после нового `upgrade head` они появляются пустыми. Уникальные email и названия залов, чужой внешний ключ и правила `CASCADE` / `SET NULL` / `RESTRICT` проверяет сама база, не только Pydantic.

Новую ревизию после изменения моделей делают так: `alembic revision --autogenerate -m "описание"`, затем файл просматривают и только после этого применяют. Уже применённую чужими базами ревизию не переписывают.

## Структура проекта

```text
.
├── app/
│   ├── main.py              # приложение, /health, подключение роутеров
│   ├── config.py            # DATABASE_URL из окружения
│   ├── database.py          # engine, Session, get_db
│   ├── models.py            # ORM-модели и внешние ключи
│   ├── schemas.py           # отдельные схемы Create / Update / Read
│   ├── services.py          # поиск 404, PATCH и откат IntegrityError
│   └── routers/             # по файлу на ресурс
├── alembic/                 # env.py и ревизии
├── tests/                   # pytest: API, правила базы, игра
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── requirements.txt
├── requirements-dev.txt
└── main.py                  # игра «Точность подхода»
```

Роутеры синхронные: драйвер базы тоже синхронный (`psycopg2`), отдельный `async def` для запросов не используется. На каждый HTTP-запрос `get_db` открывает свою сессию и закрывает её в `finally`.

## Тесты и локальные проверки

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
ruff check .
ruff format --check .
mypy main.py app
python -m pytest
```

Без `TEST_DATABASE_URL` pytest поднимает временный SQLite и прогоняет ту же миграцию Alembic. Чтобы повторить проверку CI на PostgreSQL 16:

```bash
export TEST_DATABASE_URL=postgresql+psycopg2://fitness:fitness@localhost:5432/fitness_test
python -m pytest
```

Тесты смотрят коды `201`, `204`, `404`, `409` и `422`, частичный `PATCH`, фильтры, откат после конфликта и правила внешних ключей. Отдельный тест делает `upgrade head` → `downgrade base` → `upgrade head`.

## Диагностика Compose

```bash
docker compose ps
docker compose logs api
docker compose logs db
docker compose exec api python -c "import socket; print(socket.gethostbyname('db'))"
```

Полный `DATABASE_URL` в логи лучше не печатать: в нём пароль.

## Игра «Точность подхода»

Игра запоминает число повторений и просит ввести его по памяти. Точный ответ даёт 10 очков, каждое повторение разницы снимает очко, ниже нуля раунд не уходит.

```bash
LOG_LEVEL=DEBUG python main.py
```

Логи пишутся в консоль и в `fitness-game.log`. `LOG_LEVEL` задаёт минимальный уровень, по умолчанию `INFO`. Допустимые уровни: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`.

Чтобы увидеть все пять уровней за один запуск, стартуйте с `LOG_LEVEL=DEBUG`. Первый раунд подтвердите Enter, затем введите слово и число `0`. Закройте ввод сочетанием Ctrl+D в Linux/macOS или Ctrl+Z и Enter в Windows.
