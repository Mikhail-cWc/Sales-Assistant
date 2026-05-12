# Sales Assistant

AI-ассистент продавца на маркетплейсе. Помогает с вопросами о товарах, правилах площадки, аналитике продаж и другими рабочими задачами.

## Архитектура

Микросервисное приложение на базе gRPC:

- **Chat Service** (Go, порт 50051) — управление диалогами и сообщениями, хранение в PostgreSQL
- **Agent Service** (Python, порт 50052) — LLM-агент на LangGraph, автономно выбирает инструменты для ответа

## Быстрый старт для разработки

Dev-окружение запускается через Docker Compose одной командой. Оно поднимает PostgreSQL, Qdrant, Agent Service, Chat Service, Envoy HTTP gateway и frontend c Vite HMR.

### Установка

1. **Создать локальные env/config файлы**:
```bash
cd dev
make bootstrap
```

Команда создаст `dev/docker/.env` из `dev/docker/.env.example`, `frontend/.env` из `frontend/.env.example` и файлы в `dev/generated/`, если их ещё нет.

2. **Настроить LLM и embeddings ключи** в `dev/docker/.env`:
```bash
LLM_API_KEY=sk-or-v1-...          # OpenRouter API ключ для LLM
EMBEDDINGS_API_KEY=sk-or-v1-...   # OpenRouter API ключ для Embeddings
```

3. **Запустить весь dev stack**:
```bash
make up
```

Основные адреса:

```text
Frontend:   http://localhost:5173
HTTP API:   http://localhost:8080
Chat gRPC:  localhost:50051
Agent gRPC: localhost:50052
Postgres:   localhost:9432
Qdrant:     http://localhost:6333
```

Полезные команды:

```bash
cd dev
make ps          # статус контейнеров
make logs        # логи всех сервисов
make restart     # рестарт сервисов
make down        # остановить dev stack
make up-tracing  # запустить dev stack с Langfuse/tracing profile
```

### Legacy CLI flow

Старый сценарий с ручным запуском `chat-service` и CLI-клиента оставлен для отладки:

```bash
cd dev
make generate
make docker_up
make run-all
```

Для нового локального frontend/backend flow используйте `make up`.

## Разработка

### Генерация proto файлов

```bash
make install-tools      # установить protoc плагины
make proto              # сгенерировать Go и Python код
```

### Тестирование

```bash
cd dev && make test              # все тесты
cd dev && make test_database     # тесты БД
cd dev && make test_chat_service # тесты chat-service
```

### Сборка Docker образов

```bash
make chat_service   # сборка и загрузка chat-service
make agent_service  # сборка и загрузка agent-service
```

## Структура проекта

- `api/proto/` — Protocol Buffers определения
- `go/cmd/` — Go сервисы (chat-service, chat-client)
- `services/agent-service/` — Python Agent Service (LangGraph)
- `database/migrations/` — SQL миграции
- `dev/` — локальная разработка (Docker Compose, Makefile)
- `deploy/` — Terraform конфигурация для Kubernetes
