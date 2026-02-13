# Sales Assistant

AI-ассистент продавца на маркетплейсе. Помогает с вопросами о товарах, правилах площадки, аналитике продаж и другими рабочими задачами.

## Архитектура

Микросервисное приложение на базе gRPC:

- **Chat Service** (Go, порт 50051) — управление диалогами и сообщениями, хранение в PostgreSQL
- **Agent Service** (Python, порт 50052) — LLM-агент на LangGraph, автономно выбирает инструменты для ответа

## Быстрый старт

### Установка

1. **Настроить переменные окружения** в `dev/docker/.env`:
```bash
LLM_API_KEY=sk-or-v1-...          # OpenRouter API ключ для LLM
EMBEDDINGS_API_KEY=sk-or-v1-...   # OpenRouter API ключ для Embeddings
```

2. **Сгенерировать конфиги**:
```bash
cd dev && make generate
```

3. **Запустить Docker Compose** (PostgreSQL, Qdrant, Agent Service):
```bash
cd dev && make docker_up
```

4. **Запустить Chat Service и клиент**:
```bash
cd dev && make run-all
```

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