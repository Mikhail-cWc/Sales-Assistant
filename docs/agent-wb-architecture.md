# Архитектура Агента И Интеграции С Wildberries

## Зачем этот документ

Этот документ фиксирует текущее устройство `agent-service`, его связь с LLM-агентом и новую unified-интеграцию с Wildberries. Отдельно описаны два рабочих сценария:

- один пользователь работает с агентом и своим WB-кабинетом;
- несколько пользователей работают через один и тот же `agent-service`, не смешивая кэш и данные.

Документ описывает именно текущее состояние кода в `services/agent-service`.

## Общая схема

В системе есть два основных backend-компонента:

- `chat-service` на Go управляет диалогами и отправляет gRPC-запросы в агент;
- `agent-service` на Python принимает запрос, запускает LangGraph-агента и при необходимости обращается к RAG и WB API.

Высокоуровневый поток выглядит так:

```mermaid
flowchart LR
    Client["Client / UI"] --> Chat["chat-service (Go)"]
    Chat --> Agent["agent-service (Python, gRPC)"]
    Agent --> Graph["LangGraph ReAct agent"]
    Graph --> RAG["RAG tool"]
    Graph --> WB["WB tools"]
    RAG --> Qdrant["Qdrant"]
    WB --> Cache["WB cache"]
    WB --> WbApi["Wildberries API"]
```

## Архитектура `agent-service`

### Основные слои

`agent-service` состоит из нескольких слоёв.

1. `grpc`
   Принимает входящий gRPC-запрос, собирает сообщения, поднимает request context и стримит ответ обратно.

2. `agent`
   Создаёт LangGraph ReAct-агента и регистрирует набор tools.

3. `rag`
   Ищет релевантные документы в базе знаний WB через Qdrant и embeddings.

4. `integrations/wb`
   Отвечает за доступ к Wildberries API, tenant-aware cache, request context и доменные WB-сервисы.

### Ключевые точки входа

- [server.py](/Users/nucyc/Workspaces/Sales-Assistant/services/agent-service/app/grpc/server.py)
  Создаёт зависимости приложения: LLM, embeddings, Qdrant, RAG tool и WB tools.

- [agent_service.py](/Users/nucyc/Workspaces/Sales-Assistant/services/agent-service/app/grpc/agent_service.py)
  Реализует gRPC метод `GenerateAnswer`, конвертирует запрос в сообщения LangGraph и привязывает `WBUserContext` к текущему запросу.

- [graph.py](/Users/nucyc/Workspaces/Sales-Assistant/services/agent-service/app/agent/graph.py)
  Создаёт ReAct-агента через `create_react_agent(...)`.

## Текущая архитектура WB integration

### Почему была нужна новая схема

Раньше WB-интеграция была раздроблена на несколько отдельных клиентов и локальных кэшей. Это плохо масштабировалось:

- дублировалась retry/error логика;
- кэш был process-local;
- при нескольких пользователях данные могли смешиваться;
- инструменты не использовали `user_id` из gRPC-запроса.

Теперь используется единый WB runtime.

### Структура WB integration

Текущая структура лежит в [app/integrations/wb](/Users/nucyc/Workspaces/Sales-Assistant/services/agent-service/app/integrations/wb):

- [context.py](/Users/nucyc/Workspaces/Sales-Assistant/services/agent-service/app/integrations/wb/context.py)
  `WBUserContext`, `contextvars`, bind/get текущего WB-контекста.

- [cache.py](/Users/nucyc/Workspaces/Sales-Assistant/services/agent-service/app/integrations/wb/cache.py)
  `CacheStore`, `InMemoryCacheStore`, `RedisCacheStore`, `SingleFlight`.

- [transport.py](/Users/nucyc/Workspaces/Sales-Assistant/services/agent-service/app/integrations/wb/transport.py)
  Единый transport layer поверх `AsyncWBClient`: retry, backoff, нормализация ошибок, логирование.

- [factory.py](/Users/nucyc/Workspaces/Sales-Assistant/services/agent-service/app/integrations/wb/factory.py)
  `WBServiceFactory` и `WBServiceBundle`. По текущему `WBUserContext` возвращает request-aware набор сервисов.

- [services/](/Users/nucyc/Workspaces/Sales-Assistant/services/agent-service/app/integrations/wb/services)
  Доменные сервисы WB:
  - [analytics.py](/Users/nucyc/Workspaces/Sales-Assistant/services/agent-service/app/integrations/wb/services/analytics.py)
  - [content.py](/Users/nucyc/Workspaces/Sales-Assistant/services/agent-service/app/integrations/wb/services/content.py)
  - [news.py](/Users/nucyc/Workspaces/Sales-Assistant/services/agent-service/app/integrations/wb/services/news.py)
  - [product_search.py](/Users/nucyc/Workspaces/Sales-Assistant/services/agent-service/app/integrations/wb/services/product_search.py)

- [fake_client.py](/Users/nucyc/Workspaces/Sales-Assistant/services/agent-service/app/integrations/wb/fake_client.py)
  Synthetic-реализации для локальной разработки и тестов.

### Конфигурация

WB теперь конфигурируется одним блоком `wb_integration` в [app_config.yaml](/Users/nucyc/Workspaces/Sales-Assistant/services/agent-service/app/app_config.yaml).

Ключевые поля:

- `enabled`
- `api_token`
- `timeout_seconds`
- `max_retries`
- `retry_base_delay_seconds`
- `retry_max_delay_seconds`
- `use_synthetic`
- `cache_backend`
- `redis.url`
- `cache_ttl.catalog_seconds`
- `cache_ttl.news_seconds`
- `cache_ttl.analytics_seconds`
- `cache_ttl.capability_seconds`
- `cache_ttl.task_status_seconds`

## Как работает request context для WB

`GenerateAnswer` получает `user_id` и `session_id` из gRPC-запроса.

Если `user_id` присутствует:

1. строится `WBUserContext`;
2. из WB token вычисляется `token_fingerprint`;
3. контекст привязывается к текущему async request через `contextvars`;
4. WB tools во время вызова забирают сервисы через `WBServiceFactory.for_current_user()`.

Если `user_id` отсутствует:

- агент всё ещё может отвечать через LLM и RAG;
- WB tools возвращают controlled error о недостающем контексте пользователя.

Это намеренное поведение, чтобы не создавать общий namespace для всех запросов.

## Tenant-aware cache

Кэш WB строится вокруг namespace:

`wb:{user_id}:{token_fingerprint}:...`

Это означает:

- данные разных пользователей разделены;
- при смене токена старый кэш не переиспользуется;
- capability state тоже изолирован по пользователю и токену.

### Что кэшируется

- каталог товаров продавца для `product_search`;
- аналитические read-операции;
- capability state, например доступность Jam search;
- служебные стадии задач по остаткам и скачанным результатам.

### Backend

Поддерживаются два backend-а:

- `RedisCacheStore` как production-вариант;
- `InMemoryCacheStore` для тестов и synthetic режима.

### SingleFlight

`SingleFlight` нужен для защиты от cache stampede. Если несколько одинаковых запросов одновременно запрашивают один и тот же горячий ключ, только один из них идёт наружу в WB API, а остальные ждут тот же результат.

## Доменные WB-сервисы

### `WBNewsService`

Отвечает за:

- seller info;
- seller news;
- короткий TTL-кэш новостей;
- единый формат ответа для `wb_news`.

### `WBAnalyticsService`

Отвечает за:

- funnel-аналитику;
- search analytics;
- stock snapshot;
- capability cache для Jam;
- polling и кэширование задач warehouse remains;
- формирование нормализованных envelope-ответов для инструмента `analytics`.

### `WBContentService`

Отвечает за:

- загрузку полного каталога карточек через WB Content API;
- кэш каталога;
- single-flight на повторную загрузку каталога.

### `ProductSearchService`

Это orchestration-слой над каталогом:

- ищет по `nm_id`;
- ищет по `vendor_code`;
- ищет по тексту с простым ранжированием;
- возвращает tool-friendly JSON с `meta.cache_key_scope`, `meta.match_strategy` и `meta.capabilities`.

## Инструменты агента

Сейчас агент поднимает такие инструменты:

- `rag_search`
- `wb_news`
- `analytics`
- `product_search`

### Как tools работают теперь

WB tools больше не хранят глобальные singleton-сервисы. Вместо этого они:

1. вызываются агентом;
2. получают текущий `WBUserContext` из request scope;
3. просят у `WBServiceFactory` сервисы текущего пользователя;
4. выполняют запрос в tenant-aware namespace.

Это ключевое отличие новой схемы от старой.

## Workflow: один пользователь

Ниже описан основной сценарий, когда один продавец общается с агентом.

```mermaid
sequenceDiagram
    participant U as User
    participant C as chat-service
    participant A as agent-service
    participant G as LangGraph agent
    participant F as WBServiceFactory
    participant W as Wildberries API
    participant K as Cache

    U->>C: Вопрос про товары / аналитику / новости
    C->>A: GenerateAnswer(query, user_id, session_id)
    A->>A: build WBUserContext
    A->>G: astream_events(messages)
    G->>F: for_current_user()
    F->>K: check tenant-aware cache
    alt cache hit
        K-->>F: cached value
        F-->>G: service response
    else cache miss
        F->>W: WB API request
        W-->>F: response
        F->>K: save by wb:user_id:token_fingerprint
        F-->>G: service response
    end
    G-->>A: streamed tool/model events
    A-->>C: streaming chunks + final answer
    C-->>U: answer
```

### Что важно в single-user сценарии

- один пользователь стабильно попадает в один и тот же cache namespace;
- повторные вопросы быстрее отрабатывают через кэш;
- `product_search` переиспользует каталог без лишних запросов к WB;
- capability, например отсутствие Jam, временно кэшируется и не перепроверяется на каждом запросе.

## Workflow: несколько пользователей

Теперь рассмотрим сценарий, когда один `agent-service` обслуживает нескольких продавцов.

```mermaid
sequenceDiagram
    participant U1 as User A
    participant U2 as User B
    participant A as agent-service
    participant F as WBServiceFactory
    participant K as Shared Cache
    participant W as Wildberries API

    U1->>A: GenerateAnswer(..., user_id=A)
    U2->>A: GenerateAnswer(..., user_id=B)

    A->>F: for_user(A)
    A->>F: for_user(B)

    F->>K: get wb:A:fpA:catalog
    F->>K: get wb:B:fpB:catalog

    alt cache for A exists
        K-->>F: catalog A
    else
        F->>W: load catalog for token A
        W-->>F: response A
        F->>K: set wb:A:fpA:catalog
    end

    alt cache for B exists
        K-->>F: catalog B
    else
        F->>W: load catalog for token B
        W-->>F: response B
        F->>K: set wb:B:fpB:catalog
    end
```

### Что важно в multi-user сценарии

- кэш строго разделён по `user_id` и `token_fingerprint`;
- capability одного пользователя не влияет на capability другого;
- каталог товаров одного продавца не может попасть в ответы другого;
- один shared Redis можно использовать для нескольких инстансов `agent-service`.

## Что считается границей ответственности

### Что делает `agent-service`

- принимает запрос;
- маршрутизирует его через LangGraph;
- запускает RAG tool и WB tools;
- управляет request context;
- управляет кэшем и runtime интеграцией с WB.

### Что не делает `agent-service`

- не хранит диалоги как source of truth;
- не управляет пользователями и их ролями;
- не маппит пользователя на разные WB credentials динамически из внешнего хранилища.

Сейчас credential profile фактически один на весь runtime-конфиг, а tenant isolation строится на `user_id` и `token_fingerprint`. Если позже появится отдельное хранилище пользовательских WB credentials, его логично подключать на уровне построения `WBUserContext` или внутри `WBServiceFactory`.

## Текущее состояние и следующие шаги

Текущее состояние:

- unified WB integration уже реализована;
- request-scoped WB context уже реализован;
- tenant-aware cache уже реализован;
- доменные WB-сервисы уже отделены от infra-слоя.

Полезные следующие шаги:

1. Вынести `fake_client.py` в отдельную директорию `integrations/wb/fakes`, если synthetic-runtime будет развиваться дальше.
2. Добавить отдельный doc по cache policy и TTL-решениям.
3. Добавить end-to-end сценарий с реальным Redis в локальный dev stack.
4. При необходимости ввести внешний credential resolver, если у каждого `user_id` будет свой реальный WB token.
