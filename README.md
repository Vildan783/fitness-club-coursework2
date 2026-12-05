# Fitness Club Coursework

Три практические работы по интернет-технологиям в одном репозитории. Проекты TaskFlow можно использовать для планирования тренировочных программ, задачи — для отдельных упражнений, метки — для групп мышц, комментарии — для заметок тренера.

## 1. Логирование игры

В игре «Точность подхода» нужно запомнить число повторений и ввести его по памяти. За точный ответ начисляется 10 очков. Каждое повторение разницы с целью отнимает одно очко, минимум за раунд — 0.

```bash
LOG_LEVEL=DEBUG python main.py
```

Игра работает в терминале. Логи пишутся в консоль и в `fitness-game.log`. Переменная `LOG_LEVEL` задаёт минимальный уровень, по умолчанию используется `INFO`.

| Уровень | Пример события |
| --- | --- |
| `DEBUG` | Выбрано целевое число повторений |
| `INFO` | Завершился раунд |
| `WARNING` | Введено число вне диапазона 1–100 |
| `ERROR` | Ответ не удалось прочитать как целое число |
| `CRITICAL` | Ввод закрылся до завершения игры |

Чтобы увидеть все пять уровней в одном запуске, запусти игру с `LOG_LEVEL=DEBUG`. Подтверди первый раунд клавишей Enter, затем введи слово и число 0. Закрой поток ввода сочетанием Ctrl+D в Linux/macOS или Ctrl+Z и Enter в Windows.

## 2. CI и настройка логов

GitHub Actions запускает три задания на push и pull request:

- `style` проверяет код и форматирование через Ruff.
- `analyzer` проверяет типы игры и API через mypy.
- `tests` запускает pytest для игры и API с PostgreSQL 16, затем проверяет запуск Docker Compose.

Локальные проверки из корня репозитория:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r taskflow-api/requirements-dev.txt
ruff check .
ruff format --check .
mypy main.py taskflow-api/app
python -m pytest
```

Без `TEST_DATABASE_URL` pytest использует временную SQLite. Чтобы повторить проверку CI, укажи URL отдельной тестовой PostgreSQL.

## 3. TaskFlow API

REST API использует FastAPI, Pydantic, синхронный SQLAlchemy 2, Alembic и PostgreSQL. Docker Compose ждёт готовности БД, применяет миграцию и запускает API.

```bash
cd taskflow-api
cp .env.example .env
docker compose up --build -d --wait
```

Swagger UI доступен по адресу [http://localhost:8000/docs](http://localhost:8000/docs). Маршрут [GET /health](http://localhost:8000/health) проверяет соединение с БД и возвращает HTTP 503 при её недоступности.

У всех пяти ресурсов есть операции создания, чтения списка и записи, частичного изменения и удаления.

| Ресурс | Путь | Фильтры |
| --- | --- | --- |
| Пользователи | `/v1/users` | |
| Проекты | `/v1/projects` | |
| Метки | `/v1/labels` | |
| Задачи | `/v1/tasks` | `project_id`, `status`, `priority`, `assignee_id`, `label_id` |
| Комментарии | `/v1/comments` | `task_id`, `author_id` |

```bash
curl -X POST http://localhost:8000/v1/projects \
  -H 'Content-Type: application/json' -d '{"name":"Силовые тренировки"}'
curl 'http://localhost:8000/v1/tasks?status=open'
docker compose exec api alembic current
docker compose logs api
docker compose down
```

Уровень логов API задаёт `LOG_LEVEL` в `.env`. Порт на компьютере можно изменить через `API_PORT`. При замене реквизитов PostgreSQL обнови и `DATABASE_URL`. Том `pgdata` сохраняет записи после `docker compose down`.
