# AI-Агент WB: Консолидированные инструменты (7 tools) и Workflow

## Содержание
2. [Инструменты агента](#инструменты-агента)
3. [Workflow агента](#workflow-агента)
4. [Таблица консолидации](#таблица-консолидации)

---

## Инструменты агента

### Tool 1: `analytics`

**Описание:** Консолидированный инструмент для аналитики продаж, поиска, остатков и CSV-экспортов.

**Заменяет:** `sales_funnel_analytics`, `search_analytics`, `stock_analytics`, `csv_reports_analytics`

**Домен:** `seller-analytics-api.wildberries.ru`

**Токен доступа:** Analytics API Token

**Rate Limit:** 3 запроса/минуту, интервал между запросами 20 сек

**Приоритет:** HIGH

#### Sub-actions (16 endpoint)

| Action | Описание | EP Count |
|---|---|---|
| `funnel_products` | Воронка продаж по товарам | 1 |
| `funnel_history` | История воронки за период | 1 |
| `funnel_grouped_history` | История воронки по группам | 1 |
| `search_report` | Отчёт по поисковым запросам | 1 |
| `search_groups` | Группы поисков | 1 |
| `search_details` | Детали поисков | 1 |
| `search_texts` | Текстовые поиски товара | 1 |
| `search_orders` | Заказы из поисков | 1 |
| `stock_groups` | Остатки по группам | 1 |
| `stock_products` | Остатки по товарам | 1 |
| `stock_sizes` | Остатки по размерам | 1 |
| `stock_offices` | Остатки по складам | 1 |
| `csv_create` | Создать CSV-экспорт | 1 |
| `csv_list` | Список CSV-экспортов | 1 |
| `csv_retry` | Повторить CSV-задачу | 1 |
| `csv_download` | Скачать CSV-файл | 1 |

#### Endpoints

| HTTP | Path | Action | Описание |
|---|---|---|---|
| POST | /api/analytics/v3/sales-funnel/products | funnel_products | Аналитика воронки продаж по товарам |
| POST | /api/analytics/v3/sales-funnel/products/history | funnel_history | История воронки продаж за период |
| POST | /api/analytics/v3/sales-funnel/grouped/history | funnel_grouped_history | История воронки по группам товаров |
| POST | /api/v2/search-report/report | search_report | Общий отчёт по поисковым запросам |
| POST | /api/v2/search-report/table/groups | search_groups | Таблица группирования по поисках |
| POST | /api/v2/search-report/table/details | search_details | Подробная таблица поисков |
| POST | /api/v2/search-report/product/search-texts | search_texts | Поисковые тексты по товару |
| POST | /api/v2/search-report/product/orders | search_orders | Заказы из поисков по товару |
| POST | /api/v2/stocks-report/products/groups | stock_groups | Остатки по группам |
| POST | /api/v2/stocks-report/products/products | stock_products | Остатки по товарам |
| POST | /api/v2/stocks-report/products/sizes | stock_sizes | Остатки по размерам |
| POST | /api/v2/stocks-report/offices | stock_offices | Остатки по складам |
| POST | /api/v2/nm-report/downloads | csv_create | Создать CSV-задачу |
| GET | /api/v2/nm-report/downloads | csv_list | Список CSV-задач |
| POST | /api/v2/nm-report/downloads/retry | csv_retry | Повторить CSV-задачу |
| GET | /api/v2/nm-report/downloads/file/{downloadId} | csv_download | Скачать файл CSV |

#### JSON Schema параметров

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "action": {
      "type": "string",
      "enum": [
        "funnel_products",
        "funnel_history",
        "funnel_grouped_history",
        "search_report",
        "search_groups",
        "search_details",
        "search_texts",
        "search_orders",
        "stock_groups",
        "stock_products",
        "stock_sizes",
        "stock_offices",
        "csv_create",
        "csv_list",
        "csv_retry",
        "csv_download"
      ],
      "description": "Действие в инструменте analytics"
    },
    "period": {
      "type": "object",
      "properties": {
        "start": {
          "type": "string",
          "format": "date",
          "description": "Дата начала (YYYY-MM-DD)"
        },
        "end": {
          "type": "string",
          "format": "date",
          "description": "Дата окончания (YYYY-MM-DD)"
        }
      },
      "required": ["start", "end"],
      "description": "Период анализа (для funnel_*, search_*, stock_*)"
    },
    "nmIds": {
      "type": "array",
      "items": {"type": "integer"},
      "description": "Массив ID номенклатур (NM ID)"
    },
    "withMissing": {
      "type": "boolean",
      "description": "Включить товары без продаж"
    },
    "brandNames": {
      "type": "array",
      "items": {"type": "string"},
      "description": "Массив названий брендов"
    },
    "orderBy": {
      "type": "object",
      "properties": {
        "field": {
          "type": "string",
          "enum": ["revenue", "orders", "shows", "ctr", "addToCart", "name"],
          "description": "Поле для сортировки"
        },
        "mode": {
          "type": "string",
          "enum": ["asc", "desc"],
          "description": "Направление сортировки"
        }
      },
      "description": "Параметры сортировки"
    },
    "limit": {
      "type": "integer",
      "minimum": 1,
      "maximum": 100000,
      "description": "Лимит результатов"
    },
    "offset": {
      "type": "integer",
      "minimum": 0,
      "description": "Смещение результатов"
    },
    "positionCluster": {
      "type": "integer",
      "description": "Кластер позиции в поиске"
    },
    "stockType": {
      "type": "string",
      "enum": ["all", "warehouse", "supplier"],
      "description": "Тип остатков"
    },
    "downloadId": {
      "type": "integer",
      "description": "ID CSV-задачи (для csv_download, csv_retry)"
    },
    "taskId": {
      "type": "string",
      "description": "ID задачи CSV (альтернативный идентификатор)"
    }
  },
  "required": ["action"],
  "additionalProperties": false
}
```

#### Пример ответа

```json
{
  "data": [
    {
      "nmId": 12345678,
      "vendorCode": "ABC-123",
      "name": "Товар XYZ",
      "shows": 1500,
      "clicks": 120,
      "cartAdds": 45,
      "orders": 28,
      "revenue": 84000,
      "ctr": 8.0,
      "conversionRate": 23.3,
      "orderSum": 3000
    }
  ],
  "pagination": {
    "total": 1500,
    "limit": 100,
    "offset": 0
  },
  "meta": {
    "timestamp": "2026-03-07T14:30:00Z",
    "period": {
      "start": "2026-02-07",
      "end": "2026-03-07"
    }
  }
}
```

#### Implementation Notes

**Rate Limits:**
- 3 запроса в минуту
- Queue-based executor с интервалом 20 сек между запросами
- Priority: funnel > search > stock > csv

**Caching:**
- funnel_products: TTL 1 час
- search_*: TTL 2 часа
- stock_*: TTL 30 минут
- csv_list: TTL 5 минут

**Pagination:**
- По умолчанию limit=100, максимум 100000
- Использовать offset для итерации
- Для больших наборов данных рекомендуется batch processing

**Error Handling:**
- 401: Неверный токен → перепроверить credentials
- 403: Недостаточно прав → проверить scope токена
- 429: Rate limit → ждать 20 сек и повторить
- 500: Ошибка сервера → retry с exponential backoff
- Timeout (>30 сек): Вернуть partial results или timeout error

#### Примеры вызовов

**Пример 1: Воронка продаж за последний месяц**

```python
analytics(
    action="funnel_products",
    period={
        "start": "2026-02-07",
        "end": "2026-03-07"
    },
    nmIds=[12345678, 87654321],
    orderBy={"field": "revenue", "mode": "desc"},
    limit=50
)
```

**Пример 2: История воронки по группам**

```python
analytics(
    action="funnel_grouped_history",
    period={
        "start": "2026-01-01",
        "end": "2026-03-07"
    },
    orderBy={"field": "orders", "mode": "desc"}
)
```

**Пример 3: Остатки товаров по складам**

```python
analytics(
    action="stock_offices",
    period={
        "start": "2026-03-07",
        "end": "2026-03-07"
    },
    nmIds=[12345678],
    stockType="warehouse"
)
```

---

### Tool 2: `reports`

**Описание:** Консолидированный инструмент для отчётов по продажам, финансам, складам и блокировкам.

**Заменяет:** `sales_reports`, `financial_reports`, `warehouse_reports`, `blocked_products`

**Домены:**
- `statistics-api.wildberries.ru` (продажи)
- `seller-analytics-api.wildberries.ru` (финансы, склады, блокировки)

**Токены доступа:** Statistics API Token, Analytics API Token

**Rate Limit:**
- Sales: 3 req/min
- Financial: 2 req/min
- Warehouse: 2 req/min

**Приоритет:** HIGH

#### Sub-actions (~21 endpoint)

| Action | Описание | EP Count | Домен |
|---|---|---|---|
| `sales_stocks` | Остатки товаров | 1 | statistics-api |
| `sales_orders` | Заказы за период | 1 | statistics-api |
| `sales_sales` | Продажи за период | 1 | statistics-api |
| `sales_detail` | Детальный отчёт продаж | 1 | statistics-api |
| `financial_balance` | Баланс на счёте | 1 | seller-analytics-api |
| `financial_penalties` | Штрафы и санкции | 1 | seller-analytics-api |
| `financial_deductions` | Удержания из платежей | 1 | seller-analytics-api |
| `financial_antifraud` | Статистика антифрода | 1 | seller-analytics-api |
| `financial_labeling` | Маркировка товаров | 1 | seller-analytics-api |
| `financial_paid_storage_create` | Создать отчёт платных хранилищ | 1 | seller-analytics-api |
| `financial_paid_storage_download` | Скачать отчёт платных хранилищ | 1 | seller-analytics-api |
| `financial_acceptance_create` | Создать отчёт приёмки | 1 | seller-analytics-api |
| `financial_acceptance_download` | Скачать отчёт приёмки | 1 | seller-analytics-api |
| `financial_region_sales` | Продажи по регионам | 1 | seller-analytics-api |
| `financial_brand_share` | Доля бренда | 1 | seller-analytics-api |
| `financial_goods_return` | Возвраты товаров | 1 | seller-analytics-api |
| `warehouse_remains_create` | Создать отчёт остатков склада | 1 | seller-analytics-api |
| `warehouse_remains_status` | Статус отчёта остатков | 1 | seller-analytics-api |
| `warehouse_remains_download` | Скачать отчёт остатков | 1 | seller-analytics-api |
| `blocked_items` | Список заблокированных товаров | 1 | seller-analytics-api |
| `blocked_shadowed` | Товары в тени (подавленные) | 1 | seller-analytics-api |

#### Endpoints

| HTTP | Path | Action | Описание | Домен |
|---|---|---|---|---|
| GET | /api/v1/supplier/stocks | sales_stocks | Остатки по складам | statistics-api |
| GET | /api/v1/supplier/orders | sales_orders | Заказы за период | statistics-api |
| GET | /api/v1/supplier/sales | sales_sales | Продажи за период | statistics-api |
| GET | /api/v5/supplier/reportDetailByPeriod | sales_detail | Детальный отчёт продаж | statistics-api |
| GET | /api/v1/account/balance | financial_balance | Баланс счёта | seller-analytics-api |
| GET | /api/analytics/v1/measurement-penalties | financial_penalties | Штрафы и санкции | seller-analytics-api |
| GET | /api/analytics/v1/deductions | financial_deductions | Удержания | seller-analytics-api |
| GET | /api/v1/analytics/antifraud-details | financial_antifraud | Детали антифрода | seller-analytics-api |
| GET | /api/v1/analytics/goods-labeling | financial_labeling | Маркировка товаров | seller-analytics-api |
| GET | /api/v1/paid_storage | financial_paid_storage_create | Создать отчёт платных хранилищ | seller-analytics-api |
| GET | /api/v1/paid_storage/tasks/{id}/download | financial_paid_storage_download | Скачать отчёт платных хранилищ | seller-analytics-api |
| GET | /api/v1/acceptance_report | financial_acceptance_create | Создать отчёт приёмки | seller-analytics-api |
| GET | /api/v1/acceptance_report/tasks/{id}/download | financial_acceptance_download | Скачать отчёт приёмки | seller-analytics-api |
| GET | /api/v1/analytics/region-sale | financial_region_sales | Продажи по регионам | seller-analytics-api |
| GET | /api/v1/analytics/brand-share | financial_brand_share | Доля бренда | seller-analytics-api |
| GET | /api/v1/analytics/goods-return | financial_goods_return | Возвраты товаров | seller-analytics-api |
| GET | /api/v1/warehouse_remains | warehouse_remains_create | Создать отчёт остатков | seller-analytics-api |
| GET | /api/v1/warehouse_remains/tasks/{id}/status | warehouse_remains_status | Статус отчёта остатков | seller-analytics-api |
| GET | /api/v1/warehouse_remains/tasks/{id}/download | warehouse_remains_download | Скачать отчёт остатков | seller-analytics-api |
| GET | /api/v1/analytics/banned-products/blocked | blocked_items | Заблокированные товары | seller-analytics-api |
| GET | /api/v1/analytics/banned-products/shadowed | blocked_shadowed | Товары в тени | seller-analytics-api |

#### JSON Schema параметров

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "action": {
      "type": "string",
      "enum": [
        "sales_stocks",
        "sales_orders",
        "sales_sales",
        "sales_detail",
        "financial_balance",
        "financial_penalties",
        "financial_deductions",
        "financial_antifraud",
        "financial_labeling",
        "financial_paid_storage_create",
        "financial_paid_storage_download",
        "financial_acceptance_create",
        "financial_acceptance_download",
        "financial_region_sales",
        "financial_brand_share",
        "financial_goods_return",
        "warehouse_remains_create",
        "warehouse_remains_status",
        "warehouse_remains_download",
        "blocked_items",
        "blocked_shadowed"
      ],
      "description": "Действие в инструменте reports"
    },
    "period": {
      "type": "object",
      "properties": {
        "start": {
          "type": "string",
          "format": "date",
          "description": "Дата начала (YYYY-MM-DD)"
        },
        "end": {
          "type": "string",
          "format": "date",
          "description": "Дата окончания (YYYY-MM-DD)"
        }
      },
      "required": ["start", "end"],
      "description": "Период отчёта"
    },
    "nmIds": {
      "type": "array",
      "items": {"type": "integer"},
      "description": "Фильтр по ID номенклатур"
    },
    "taskId": {
      "type": "string",
      "description": "ID задачи (для *_status, *_download)"
    },
    "limit": {
      "type": "integer",
      "minimum": 1,
      "maximum": 100000,
      "description": "Лимит результатов"
    },
    "offset": {
      "type": "integer",
      "minimum": 0,
      "description": "Смещение результатов"
    }
  },
  "required": ["action"],
  "additionalProperties": false
}
```

#### Пример ответа

```json
{
  "data": {
    "sales": [
      {
        "nmId": 12345678,
        "vendorCode": "ABC-123",
        "name": "Товар XYZ",
        "quantity": 150,
        "revenue": 450000,
        "returnRate": 2.5,
        "averageCheck": 3000
      }
    ],
    "balance": {
      "current": 1250000,
      "available": 1200000,
      "frozen": 50000,
      "currency": "RUB"
    }
  },
  "pagination": {
    "total": 250,
    "limit": 100,
    "offset": 0
  },
  "meta": {
    "timestamp": "2026-03-07T14:30:00Z",
    "period": {
      "start": "2026-02-07",
      "end": "2026-03-07"
    }
  }
}
```

#### Implementation Notes

**Rate Limits:**
- Sales endpoints: 3 req/min (statistics-api)
- Financial endpoints: 2 req/min (seller-analytics-api)
- Warehouse endpoints: 2 req/min (seller-analytics-api)
- Manage queue with priority: sales > financial > warehouse > blocked

**Caching:**
- sales_*: TTL 2 часа
- financial_balance: TTL 15 минут
- financial_deductions/penalties: TTL 1 час
- warehouse_*: TTL 30 минут
- blocked_*: TTL 1 час

**Async Tasks:**
- financial_paid_storage_create, financial_acceptance_create, warehouse_remains_create возвращают taskId
- Использовать *_status для проверки статуса
- Когда status=COMPLETED, вызвать *_download

**Error Handling:**
- 401: Неверный токен
- 403: Недостаточно прав
- 503: Service unavailable → retry с exponential backoff
- Timeout > 30 сек: вернуть partial results

#### Примеры вызовов

**Пример 1: Баланс счёта**

```python
reports(
    action="financial_balance"
)
```

**Пример 2: Продажи за период с фильтром по товарам**

```python
reports(
    action="sales_sales",
    period={
        "start": "2026-02-01",
        "end": "2026-03-07"
    },
    nmIds=[12345678, 87654321],
    limit=1000
)
```

**Пример 3: Создать и скачать отчёт остатков склада**

```python
# Сначала создаём отчёт
task_response = reports(
    action="warehouse_remains_create",
    period={
        "start": "2026-03-07",
        "end": "2026-03-07"
    }
)

# Затем скачиваем после завершения
reports(
    action="warehouse_remains_download",
    taskId=task_response["taskId"]
)
```

---

### Tool 3: `products`

**Описание:** Консолидированный инструмент для работы с карточками товаров, ценами, тарифами и справочниками.

**Заменяет:** `product_cards_reader`, `prices_reader`, `tariffs_info`, `content_directories`

**Домены:**
- `content-api.wildberries.ru` (карточки, справочники)
- `discounts-prices-api.wildberries.ru` (цены)
- `common-api.wildberries.ru` (тарифы)

**Токены доступа:** Content API Token, Prices API Token

**Rate Limit:**
- Content: 5 req/min
- Prices: 5 req/min
- Tariffs: 10 req/min

**Приоритет:** MEDIUM

#### Sub-actions (~23 endpoint)

| Action | Описание | EP Count | Домен |
|---|---|---|---|
| `cards_list` | Список карточек товаров | 1 | content-api |
| `cards_limits` | Лимиты на карточки | 1 | content-api |
| `cards_errors` | Ошибки в карточках | 1 | content-api |
| `cards_tags` | Теги товаров | 1 | content-api |
| `prices_list` | Список цен | 1 | discounts-prices-api |
| `prices_filter` | Фильтр цен | 1 | discounts-prices-api |
| `prices_size_nm` | Цены по размерам (NM ID) | 1 | discounts-prices-api |
| `prices_history` | История цен | 1 | discounts-prices-api |
| `prices_quarantine` | Товары в карантине | 1 | discounts-prices-api |
| `tariffs_commission` | Комиссии WB | 1 | common-api |
| `tariffs_box` | Тариф на коробку | 1 | common-api |
| `tariffs_pallet` | Тариф на поддон | 1 | common-api |
| `tariffs_acceptance` | Коэффициенты приёмки | 1 | common-api |
| `tariffs_return` | Тариф на возврат | 1 | common-api |
| `directory_objects_parent` | Все родительские категории | 1 | content-api |
| `directory_objects_all` | Все объекты (категории) | 1 | content-api |
| `directory_charcs` | Характеристики по категории | 1 | content-api |
| `directory_colors` | Справочник цветов | 1 | content-api |
| `directory_kinds` | Справочник видов | 1 | content-api |
| `directory_countries` | Справочник стран | 1 | content-api |
| `directory_seasons` | Справочник сезонов | 1 | content-api |
| `directory_vat` | Справочник НДС | 1 | content-api |
| `directory_tnved` | Справочник ТНВЭД | 1 | content-api |

#### Endpoints

| HTTP | Path | Action | Описание | Домен |
|---|---|---|---|---|
| POST | /content/v2/get/cards/list | cards_list | Список карточек товаров | content-api |
| GET | /content/v2/cards/limits | cards_limits | Лимиты на карточки | content-api |
| POST | /content/v2/cards/error/list | cards_errors | Список ошибок карточек | content-api |
| GET | /content/v2/tags | cards_tags | Теги товаров | content-api |
| GET | /api/v2/list/goods/filter | prices_list | Список товаров и цен | discounts-prices-api |
| POST | /api/v2/list/goods/filter | prices_filter | Фильтр товаров по цене | discounts-prices-api |
| GET | /api/v2/list/goods/size/nm | prices_size_nm | Цены по размерам и NM ID | discounts-prices-api |
| GET | /api/v2/history/goods/size | prices_history | История цен по размерам | discounts-prices-api |
| GET | /api/v2/quarantine/goods | prices_quarantine | Товары в карантине цен | discounts-prices-api |
| GET | /api/v1/tariffs/commission | tariffs_commission | Комиссии WB по категориям | common-api |
| GET | /api/v1/tariffs/box | tariffs_box | Тариф на доставку в коробке | common-api |
| GET | /api/v1/tariffs/pallet | tariffs_pallet | Тариф на доставку на поддоне | common-api |
| GET | /api/tariffs/v1/acceptance/coefficients | tariffs_acceptance | Коэффициенты приёмки | common-api |
| GET | /api/v1/tariffs/return | tariffs_return | Тариф на возврат товара | common-api |
| GET | /content/v2/object/parent/all | directory_objects_parent | Все родительские категории | content-api |
| GET | /content/v2/object/all | directory_objects_all | Все объекты (категории) | content-api |
| GET | /content/v2/object/charcs/{subjectId} | directory_charcs | Характеристики по категории | content-api |
| GET | /content/v2/directory/colors | directory_colors | Справочник цветов | content-api |
| GET | /content/v2/directory/kinds | directory_kinds | Справочник видов | content-api |
| GET | /content/v2/directory/countries | directory_countries | Справочник стран | content-api |
| GET | /content/v2/directory/seasons | directory_seasons | Справочник сезонов | content-api |
| GET | /content/v2/directory/vat | directory_vat | Справочник НДС | content-api |
| GET | /content/v2/directory/tnved | directory_tnved | Справочник ТНВЭД | content-api |

#### JSON Schema параметров

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "action": {
      "type": "string",
      "enum": [
        "cards_list",
        "cards_limits",
        "cards_errors",
        "cards_tags",
        "prices_list",
        "prices_filter",
        "prices_size_nm",
        "prices_history",
        "prices_quarantine",
        "tariffs_commission",
        "tariffs_box",
        "tariffs_pallet",
        "tariffs_acceptance",
        "tariffs_return",
        "directory_objects_parent",
        "directory_objects_all",
        "directory_charcs",
        "directory_colors",
        "directory_kinds",
        "directory_countries",
        "directory_seasons",
        "directory_vat",
        "directory_tnved"
      ],
      "description": "Действие в инструменте products"
    },
    "nmIds": {
      "type": "array",
      "items": {"type": "integer"},
      "description": "Массив ID номенклатур"
    },
    "tagIds": {
      "type": "array",
      "items": {"type": "integer"},
      "description": "Массив ID тегов"
    },
    "subjectIds": {
      "type": "array",
      "items": {"type": "integer"},
      "description": "Массив ID категорий (для directory_charcs)"
    },
    "priceMin": {
      "type": "number",
      "description": "Минимальная цена"
    },
    "priceMax": {
      "type": "number",
      "description": "Максимальная цена"
    },
    "period": {
      "type": "object",
      "properties": {
        "start": {
          "type": "string",
          "format": "date",
          "description": "Дата начала"
        },
        "end": {
          "type": "string",
          "format": "date",
          "description": "Дата окончания"
        }
      },
      "description": "Период истории цен"
    },
    "limit": {
      "type": "integer",
      "minimum": 1,
      "maximum": 10000,
      "description": "Лимит результатов"
    },
    "offset": {
      "type": "integer",
      "minimum": 0,
      "description": "Смещение результатов"
    }
  },
  "required": ["action"],
  "additionalProperties": false
}
```

#### Пример ответа

```json
{
  "data": {
    "cards": [
      {
        "nmId": 12345678,
        "vendorCode": "ABC-123",
        "name": "Товар XYZ",
        "price": 2999,
        "discount": 15,
        "finalPrice": 2549,
        "currency": "RUB",
        "subjectName": "Одежда",
        "brands": ["Brand XYZ"]
      }
    ],
    "tariffs": {
      "commission": 17.5,
      "boxCost": 45,
      "palletCost": 100,
      "returnCost": 20
    },
    "directories": [
      {
        "id": 1001,
        "name": "Красный",
        "type": "color"
      }
    ]
  },
  "pagination": {
    "total": 500,
    "limit": 100,
    "offset": 0
  },
  "meta": {
    "timestamp": "2026-03-07T14:30:00Z"
  }
}
```

#### Implementation Notes

**Rate Limits:**
- Cards/Content: 5 req/min
- Prices: 5 req/min
- Tariffs: 10 req/min
- Queue management by domain

**Caching:**
- cards_list: TTL 1 час
- prices_*: TTL 30 минут
- tariffs_*: TTL 2 часа (стабильные данные)
- directory_*: TTL 4 часа

**Batch Processing:**
- Использовать limit/offset для больших наборов
- Для массовых операций рекомендуется chunking (по 100 элементов)

**Error Handling:**
- 400: Invalid parameters
- 401: Invalid token
- 429: Rate limit → retry

#### Примеры вызовов

**Пример 1: Список карточек товаров**

```python
products(
    action="cards_list",
    nmIds=[12345678, 87654321],
    limit=100
)
```

**Пример 2: Получить текущие цены и скидки**

```python
products(
    action="prices_list",
    nmIds=[12345678],
    limit=50
)
```

**Пример 3: Справочник категорий и характеристик**

```python
products(
    action="directory_objects_all"
)

# Затем получить характеристики конкретной категории
products(
    action="directory_charcs",
    subjectIds=[1001]
)
```

---

### Tool 4: `feedback`

**Описание:** Консолидированный инструмент для работы с отзывами и вопросами (чтение и ответы).

**Заменяет:** `reviews_reader`, `reviews_responder`, `questions_reader`, `questions_responder`

**Домены:**
- `feedbacks-api.wildberries.ru` (отзывы)
- `questions-api.wildberries.ru` (вопросы)

**Токены доступа:** Feedbacks API Token, Questions API Token

**Rate Limit:** 5 req/min (read), 2 req/min (write)

**Приоритет:** MEDIUM

**⚠️ WRITE операции требуют явного подтверждения пользователя**

#### Sub-actions (~16 endpoint)

| Action | Описание | EP Count | Тип |
|---|---|---|---|
| `feedback_list` | Список отзывов | 1 | READ |
| `feedback_count_unanswered` | Количество неотвеченных | 1 | READ |
| `feedback_count` | Общее количество отзывов | 1 | READ |
| `feedback_get` | Отзыв по ID | 1 | READ |
| `feedback_archive` | Архивные отзывы | 1 | READ |
| `feedback_pins_list` | Прикреплённые отзывы | 1 | READ |
| `feedback_pins_count` | Количество прикреплённых | 1 | READ |
| `feedback_pins_limits` | Лимиты на прикрепления | 1 | READ |
| `feedback_answer_create` | Ответить на отзыв | 1 | WRITE |
| `feedback_answer_update` | Обновить ответ на отзыв | 1 | WRITE |
| `questions_list` | Список вопросов | 1 | READ |
| `questions_count_unanswered` | Количество неотвеченных | 1 | READ |
| `questions_count` | Общее количество вопросов | 1 | READ |
| `questions_get` | Вопрос по ID | 1 | READ |
| `questions_answer` | Ответить на вопрос | 1 | WRITE |
| `new_feedbacks_questions` | Новые отзывы и вопросы | 1 | READ |

#### Endpoints

| HTTP | Path | Action | Описание | Тип |
|---|---|---|---|---|
| GET | /api/v1/feedbacks | feedback_list | Список отзывов с фильтрами | READ |
| GET | /api/v1/feedbacks/count-unanswered | feedback_count_unanswered | Количество неотвеченных отзывов | READ |
| GET | /api/v1/feedbacks/count | feedback_count | Общее количество отзывов | READ |
| GET | /api/v1/feedback | feedback_get | Отзыв по ID | READ |
| GET | /api/v1/feedbacks/archive | feedback_archive | Архивные отзывы | READ |
| GET | /api/feedbacks/v1/pins | feedback_pins_list | Прикреплённые отзывы | READ |
| GET | /api/feedbacks/v1/pins/count | feedback_pins_count | Количество прикреплённых | READ |
| GET | /api/feedbacks/v1/pins/limits | feedback_pins_limits | Лимиты на прикрепления | READ |
| POST | /api/v1/feedbacks/answer | feedback_answer_create | Создать ответ на отзыв | WRITE |
| PATCH | /api/v1/feedbacks/answer | feedback_answer_update | Обновить ответ на отзыв | WRITE |
| GET | /api/v1/questions | questions_list | Список вопросов | READ |
| GET | /api/v1/questions/count-unanswered | questions_count_unanswered | Кол-во неотвеченных вопросов | READ |
| GET | /api/v1/questions/count | questions_count | Общее количество вопросов | READ |
| GET | /api/v1/question | questions_get | Вопрос по ID | READ |
| PATCH | /api/v1/questions | questions_answer | Ответить на вопрос | WRITE |
| GET | /api/v1/new-feedbacks-questions | new_feedbacks_questions | Новые отзывы и вопросы | READ |

#### JSON Schema параметров

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "action": {
      "type": "string",
      "enum": [
        "feedback_list",
        "feedback_count_unanswered",
        "feedback_count",
        "feedback_get",
        "feedback_archive",
        "feedback_pins_list",
        "feedback_pins_count",
        "feedback_pins_limits",
        "feedback_answer_create",
        "feedback_answer_update",
        "questions_list",
        "questions_count_unanswered",
        "questions_count",
        "questions_get",
        "questions_answer",
        "new_feedbacks_questions"
      ],
      "description": "Действие в инструменте feedback"
    },
    "feedbackId": {
      "type": "integer",
      "description": "ID отзыва (для feedback_get, feedback_answer_*)"
    },
    "questionId": {
      "type": "integer",
      "description": "ID вопроса (для questions_get, questions_answer)"
    },
    "nmId": {
      "type": "integer",
      "description": "ID номенклатуры для фильтрации"
    },
    "isAnswered": {
      "type": "boolean",
      "description": "Фильтр по статусу ответа"
    },
    "minRating": {
      "type": "integer",
      "minimum": 1,
      "maximum": 5,
      "description": "Минимальная оценка (для отзывов)"
    },
    "maxRating": {
      "type": "integer",
      "minimum": 1,
      "maximum": 5,
      "description": "Максимальная оценка (для отзывов)"
    },
    "text": {
      "type": "string",
      "maxLength": 5000,
      "description": "Текст ответа (для *_answer_create, questions_answer)"
    },
    "limit": {
      "type": "integer",
      "minimum": 1,
      "maximum": 10000,
      "description": "Лимит результатов"
    },
    "offset": {
      "type": "integer",
      "minimum": 0,
      "description": "Смещение результатов"
    }
  },
  "required": ["action"],
  "additionalProperties": false
}
```

#### Пример ответа

```json
{
  "data": {
    "feedbacks": [
      {
        "id": 98765432,
        "nmId": 12345678,
        "rating": 4,
        "text": "Хороший товар, но пришёл с опозданием",
        "author": "Иван И.",
        "createdAt": "2026-03-05T10:30:00Z",
        "isAnswered": true,
        "answer": {
          "text": "Спасибо за отзыв, мы разберёмся с логистикой",
          "createdAt": "2026-03-05T15:45:00Z"
        }
      }
    ],
    "questions": [
      {
        "id": 87654321,
        "nmId": 12345678,
        "text": "Есть ли другие размеры?",
        "author": "Мария М.",
        "createdAt": "2026-03-06T09:00:00Z",
        "isAnswered": false
      }
    ]
  },
  "meta": {
    "unansweredCount": 5,
    "totalCount": 156
  }
}
```

#### Implementation Notes

**Rate Limits:**
- READ операции: 5 req/min
- WRITE операции: 2 req/min (требуют подтверждение)
- Separate queues for read/write

**Caching:**
- feedback_list: TTL 10 минут
- feedback_count_unanswered: TTL 5 минут
- questions_list: TTL 10 минут
- questions_count_unanswered: TTL 5 минут

**Write Confirmation:**
- WRITE операции (feedback_answer_*, questions_answer) требуют явного подтверждения:
  ```
  Вы хотите ответить на отзыв #98765432?
  Текст: "Спасибо за отзыв..."
  [Подтвердить] [Отмена]
  ```

**Pagination:**
- Использовать limit/offset
- По умолчанию limit=100

**Error Handling:**
- 401: Invalid token
- 403: Forbidden (no write permission)
- 429: Rate limit
- 500: Server error → retry

#### Примеры вызовов

**Пример 1: Список неотвеченных отзывов**

```python
feedback(
    action="feedback_list",
    isAnswered=False,
    limit=50
)
```

**Пример 2: Получить количество неотвеченных вопросов**

```python
feedback(
    action="questions_count_unanswered"
)
```

**Пример 3: Ответить на отзыв (требует подтверждение)**

```python
# ТРЕБУЕТ ЯВНОГО ПОДТВЕРЖДЕНИЯ!
feedback(
    action="feedback_answer_create",
    feedbackId=98765432,
    text="Спасибо за отзыв! Мы предпримем меры по улучшению доставки."
)
```

---

### Tool 5: `ads`

**Описание:** Инструмент для управления объявлениями и получения статистики по рекламе.

**Заменяет:** `ads_analytics`

**Домен:** `advert-api.wildberries.ru`

**Токен доступа:** Promotion API Token

**Rate Limit:** 3 req/min

**Приоритет:** MEDIUM

#### Sub-actions (8 endpoint)

| Action | Описание | EP Count |
|---|---|---|
| `promo_count` | Количество активных акций | 1 |
| `adverts_list` | Список объявлений | 1 |
| `balance` | Баланс рекламного счёта | 1 |
| `budget` | Бюджет кампаний | 1 |
| `fullstats` | Полная статистика | 1 |
| `updates` | Обновления кампаний | 1 |
| `payments` | История платежей | 1 |
| `search_stats` | Статистика поиска | 1 |

#### Endpoints

| HTTP | Path | Action | Описание |
|---|---|---|---|
| GET | /adv/v1/promotion/count | promo_count | Количество активных акций |
| GET | /api/advert/v2/adverts | adverts_list | Список объявлений и их статусы |
| GET | /adv/v1/balance | balance | Баланс рекламного счёта |
| GET | /adv/v1/budget | budget | Бюджеты кампаний |
| GET | /adv/v3/fullstats | fullstats | Полная статистика рекламы |
| GET | /adv/v1/upd | updates | Последние обновления кампаний |
| GET | /adv/v1/payments | payments | История платежей |
| POST | /adv/v0/normquery/stats | search_stats | Статистика нормализованных поисков |

#### JSON Schema параметров

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "action": {
      "type": "string",
      "enum": [
        "promo_count",
        "adverts_list",
        "balance",
        "budget",
        "fullstats",
        "updates",
        "payments",
        "search_stats"
      ],
      "description": "Действие в инструменте ads"
    },
    "period": {
      "type": "object",
      "properties": {
        "start": {
          "type": "string",
          "format": "date",
          "description": "Дата начала"
        },
        "end": {
          "type": "string",
          "format": "date",
          "description": "Дата окончания"
        }
      },
      "description": "Период статистики"
    },
    "status": {
      "type": "string",
      "enum": ["active", "paused", "closed", "archived"],
      "description": "Статус объявления"
    },
    "limit": {
      "type": "integer",
      "minimum": 1,
      "maximum": 1000,
      "description": "Лимит результатов"
    },
    "offset": {
      "type": "integer",
      "minimum": 0,
      "description": "Смещение результатов"
    }
  },
  "required": ["action"],
  "additionalProperties": false
}
```

#### Пример ответа

```json
{
  "data": {
    "adverts": [
      {
        "advertId": 5001,
        "type": "promoted",
        "name": "Акция на товар XYZ",
        "status": "active",
        "budget": 10000,
        "spent": 3450,
        "startDate": "2026-02-01",
        "endDate": "2026-03-31",
        "impressions": 50000,
        "clicks": 2500,
        "orders": 180,
        "revenue": 540000
      }
    ],
    "balance": {
      "current": 6550,
      "available": 5000,
      "frozen": 1550,
      "currency": "RUB"
    }
  },
  "meta": {
    "timestamp": "2026-03-07T14:30:00Z"
  }
}
```

#### Implementation Notes

**Rate Limits:**
- 3 req/min (advert-api)

**Caching:**
- promo_count: TTL 10 минут
- balance: TTL 5 минут
- fullstats: TTL 30 минут
- adverts_list: TTL 15 минут

**Error Handling:**
- 401: Invalid token
- 429: Rate limit
- 503: Service unavailable

#### Примеры вызовов

**Пример 1: Баланс рекламного счёта**

```python
ads(
    action="balance"
)
```

**Пример 2: Статистика активных объявлений**

```python
ads(
    action="fullstats",
    period={
        "start": "2026-02-07",
        "end": "2026-03-07"
    },
    status="active"
)
```

---

### Tool 6: `operations`

**Описание:** Консолидированный инструмент для управления заказами, поставками, акциями, возвратами и документами.

**Заменяет:** `orders_monitor`, `supplies_monitor`, `promotions_monitor`, `returns_monitor`, `documents_reader`

**Домены:**
- `marketplace-api.wildberries.ru` (заказы, поставки)

**Токены доступа:** Marketplace API Token

**Rate Limit:** 5 req/min

**Приоритет:** HIGH

#### Sub-actions (~27 endpoint)

| Action | Описание | EP Count |
|---|---|---|
| `orders_new_fbs` | Новые заказы FBS | 1 |
| `orders_info_fbs` | Информация о заказах FBS | 1 |
| `orders_status_fbs` | Обновить статус заказа FBS | 1 |
| `orders_new_dbw` | Новые заказы DBW | 1 |
| `orders_info_dbw` | Информация о заказах DBW | 1 |
| `orders_new_dbs` | Новые заказы DBS | 1 |
| `orders_info_dbs` | Информация о заказах DBS | 1 |
| `orders_new_clickcollect` | Новые заказы Click&Collect | 1 |
| `orders_info_clickcollect` | Информация Click&Collect | 1 |
| `supplies_offices` | Список офисов приёмки | 1 |
| `supplies_warehouses` | Список складов | 1 |
| `supplies_list_v3` | Список поставок (v3) | 1 |
| `supplies_info_v3` | Информация о поставке (v3) | 1 |
| `supplies_acceptance_options` | Опции приёмки | 1 |
| `supplies_create` | Создать поставку | 1 |
| `supplies_info_v1` | Информация о поставке (v1) | 1 |
| `supplies_goods` | Товары в поставке | 1 |
| `supplies_warehouses_v1` | Список складов (v1) | 1 |
| `supplies_tariffs` | Тарифы доставки | 1 |
| `promotions_calendar` | Календарь акций | 1 |
| `promotions_details` | Детали акций | 1 |
| `promotions_nomenclatures` | Номенклатуры в акциях | 1 |
| `returns_claims` | Рекламации и возвраты | 1 |
| `documents_categories` | Категории документов | 1 |
| `documents_list` | Список документов | 1 |
| `documents_download` | Скачать документ | 1 |
| `documents_download_all` | Скачать все документы | 1 |

#### Endpoints

| HTTP | Path | Action | Описание |
|---|---|---|---|
| GET | /api/v3/orders/new | orders_new_fbs | Новые заказы FBS |
| GET | /api/v3/orders | orders_info_fbs | Информация о заказах FBS |
| POST | /api/v3/orders/status | orders_status_fbs | Обновить статус заказа FBS |
| GET | /api/v3/dbw/orders/new | orders_new_dbw | Новые заказы DBW |
| GET | /api/v3/dbw/orders | orders_info_dbw | Информация о заказах DBW |
| GET | /api/v3/dbs/orders/new | orders_new_dbs | Новые заказы DBS |
| GET | /api/v3/dbs/orders | orders_info_dbs | Информация о заказах DBS |
| GET | /api/v3/click-collect/orders/new | orders_new_clickcollect | Новые заказы Click&Collect |
| GET | /api/v3/click-collect/orders | orders_info_clickcollect | Информация Click&Collect |
| GET | /api/v3/offices | supplies_offices | Список офисов приёмки |
| GET | /api/v3/warehouses | supplies_warehouses | Список складов |
| GET | /api/v3/supplies | supplies_list_v3 | Список поставок (v3) |
| GET | /api/v3/supplies/{id} | supplies_info_v3 | Информация о поставке (v3) |
| POST | /api/v1/acceptance/options | supplies_acceptance_options | Опции приёмки товара |
| POST | /api/v1/supplies | supplies_create | Создать новую поставку |
| GET | /api/v1/supplies/{id} | supplies_info_v1 | Информация о поставке (v1) |
| GET | /api/v1/supplies/{id}/goods | supplies_goods | Товары в поставке |
| GET | /api/v1/warehouses | supplies_warehouses_v1 | Список складов (v1) |
| GET | /api/v1/transit-tariffs | supplies_tariffs | Тарифы на доставку |
| GET | /api/v1/calendar/promotions | promotions_calendar | Календарь акций |
| GET | /api/v1/calendar/promotions/details | promotions_details | Детали акций |
| GET | /api/v1/calendar/promotions/nomenclatures | promotions_nomenclatures | Номенклатуры в акциях |
| GET | /api/v1/claims | returns_claims | Рекламации и возвраты |
| GET | /api/v1/documents/categories | documents_categories | Категории документов |
| GET | /api/v1/documents/list | documents_list | Список документов |
| GET | /api/v1/documents/download | documents_download | Скачать документ |
| POST | /api/v1/documents/download/all | documents_download_all | Скачать все документы |

#### JSON Schema параметров

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "action": {
      "type": "string",
      "enum": [
        "orders_new_fbs",
        "orders_info_fbs",
        "orders_status_fbs",
        "orders_new_dbw",
        "orders_info_dbw",
        "orders_new_dbs",
        "orders_info_dbs",
        "orders_new_clickcollect",
        "orders_info_clickcollect",
        "supplies_offices",
        "supplies_warehouses",
        "supplies_list_v3",
        "supplies_info_v3",
        "supplies_acceptance_options",
        "supplies_create",
        "supplies_info_v1",
        "supplies_goods",
        "supplies_warehouses_v1",
        "supplies_tariffs",
        "promotions_calendar",
        "promotions_details",
        "promotions_nomenclatures",
        "returns_claims",
        "documents_categories",
        "documents_list",
        "documents_download",
        "documents_download_all"
      ],
      "description": "Действие в инструменте operations"
    },
    "orderId": {
      "type": "integer",
      "description": "ID заказа"
    },
    "suppliesId": {
      "type": "string",
      "description": "ID поставки"
    },
    "status": {
      "type": "string",
      "enum": ["new", "confirmed", "packed", "shipped", "delivered", "cancelled"],
      "description": "Статус заказа/поставки"
    },
    "period": {
      "type": "object",
      "properties": {
        "start": {
          "type": "string",
          "format": "date"
        },
        "end": {
          "type": "string",
          "format": "date"
        }
      },
      "description": "Период фильтрации"
    },
    "nmIds": {
      "type": "array",
      "items": {"type": "integer"},
      "description": "Массив ID товаров"
    },
    "limit": {
      "type": "integer",
      "minimum": 1,
      "maximum": 10000
    },
    "offset": {
      "type": "integer",
      "minimum": 0
    }
  },
  "required": ["action"],
  "additionalProperties": false
}
```

#### Пример ответа

```json
{
  "data": {
    "orders": [
      {
        "orderId": 555000123,
        "nmId": 12345678,
        "price": 2999,
        "quantity": 1,
        "status": "new",
        "createdAt": "2026-03-07T12:00:00Z",
        "saleId": "sale_123"
      }
    ],
    "supplies": [
      {
        "supplyId": "sup_001",
        "name": "Поставка от 7 марта",
        "status": "active",
        "createdAt": "2026-03-07T08:00:00Z",
        "totalGoods": 150,
        "warehouseId": 123
      }
    ]
  },
  "pagination": {
    "total": 500,
    "limit": 100,
    "offset": 0
  }
}
```

#### Implementation Notes

**Rate Limits:**
- 5 req/min (marketplace-api)

**Caching:**
- orders_new_*: TTL 5 минут
- orders_info_*: TTL 15 минут
- supplies_*: TTL 30 минут
- promotions_*: TTL 2 часа

**Write Operations:**
- orders_status_fbs требует подтверждение
- supplies_create требует подтверждение

**Error Handling:**
- 401: Invalid token
- 429: Rate limit
- 503: Service unavailable

#### Примеры вызовов

**Пример 1: Новые заказы FBS**

```python
operations(
    action="orders_new_fbs",
    limit=100
)
```

**Пример 2: Информация о поставке**

```python
operations(
    action="supplies_info_v3",
    suppliesId="sup_001"
)
```

**Пример 3: Календарь акций**

```python
operations(
    action="promotions_calendar"
)
```

---

### Tool 7: `manage`

**Описание:** Инструмент для управления ценами и контентом товаров. **ВАЖНО: Все операции требуют явного подтверждения пользователя.**

**Заменяет:** `prices_manager`, `content_manager`

**Домены:**
- `discounts-prices-api.wildberries.ru` (цены)
- `content-api.wildberries.ru` (контент)

**Токены доступа:** Prices API Token, Content API Token

**Rate Limit:** 2 req/min (write operations)

**Приоритет:** LOW

**⚠️ КРИТИЧНО: Все операции требуют явного подтверждения пользователя**

#### Sub-actions (5 endpoint)

| Action | Описание | EP Count | Требует подтверждение |
|---|---|---|---|
| `prices_upload` | Загрузить новые цены | 1 | ✅ ДА |
| `prices_upload_size` | Загрузить цены по размерам | 1 | ✅ ДА |
| `cards_upload` | Загрузить карточки товаров | 1 | ✅ ДА |
| `cards_update` | Обновить карточки товаров | 1 | ✅ ДА |
| `barcodes_upload` | Загрузить баркоды | 1 | ✅ ДА |

#### Endpoints

| HTTP | Path | Action | Описание |
|---|---|---|---|
| POST | /api/v2/upload/task | prices_upload | Загрузить новые цены |
| POST | /api/v2/upload/task/size | prices_upload_size | Загрузить цены по размерам |
| POST | /content/v2/cards/upload | cards_upload | Загрузить новые карточки |
| POST | /content/v2/cards/update | cards_update | Обновить существующие карточки |
| POST | /content/v2/barcodes | barcodes_upload | Загрузить баркоды |

#### JSON Schema параметров

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "action": {
      "type": "string",
      "enum": [
        "prices_upload",
        "prices_upload_size",
        "cards_upload",
        "cards_update",
        "barcodes_upload"
      ],
      "description": "Действие в инструменте manage"
    },
    "data": {
      "type": "array",
      "items": {
        "oneOf": [
          {
            "type": "object",
            "properties": {
              "nmId": {"type": "integer"},
              "price": {"type": "number", "minimum": 0},
              "discount": {"type": "integer", "minimum": 0, "maximum": 100}
            },
            "required": ["nmId", "price"],
            "description": "Данные для prices_upload"
          },
          {
            "type": "object",
            "properties": {
              "nmId": {"type": "integer"},
              "sizes": {
                "type": "array",
                "items": {
                  "type": "object",
                  "properties": {
                    "skuId": {"type": "string"},
                    "price": {"type": "number"},
                    "discount": {"type": "integer"}
                  }
                }
              }
            },
            "description": "Данные для prices_upload_size"
          },
          {
            "type": "object",
            "properties": {
              "nmId": {"type": "integer"},
              "vendorCode": {"type": "string"},
              "name": {"type": "string"},
              "description": {"type": "string"},
              "brand": {"type": "string"},
              "category": {"type": "string"}
            },
            "description": "Данные для cards_upload/cards_update"
          }
        ]
      },
      "description": "Массив данных для загрузки/обновления"
    },
    "dryRun": {
      "type": "boolean",
      "description": "Проверить данные без сохранения (dry run)"
    }
  },
  "required": ["action", "data"],
  "additionalProperties": false
}
```

#### Пример ответа

```json
{
  "data": {
    "taskId": "task_20260307_001",
    "action": "prices_upload",
    "status": "pending",
    "itemsToProcess": 150,
    "itemsProcessed": 0,
    "errors": [],
    "createdAt": "2026-03-07T14:30:00Z",
    "estimatedCompletionTime": 300
  },
  "meta": {
    "confirmation": {
      "required": true,
      "message": "Вы собираетесь загрузить 150 цен. Это может занять до 5 минут.",
      "allowRetry": true
    }
  }
}
```

#### Implementation Notes

**Rate Limits:**
- 2 req/min (write operations)
- Queue-based execution

**Caching:**
- N/A (все операции write)

**User Confirmation Protocol:**

Все операции требуют двухэтапного подтверждения:

1. **Первый этап (preview):** Агент показывает user'у:
   - Какое действие будет выполнено
   - Сколько элементов затронуто
   - Возможные риски (например, скидки выше 50%)
   - Опцию для dry-run

2. **Второй этап (confirm):** После просмотра user должен явно подтвердить:
   ```
   Подтверждаете ли вы загрузку 150 цен?
   [✓ Подтвердить] [✗ Отмена] [? Проверить]
   ```

**Batch Processing:**
- Автоматически разбивает большие загрузки на батчи (макс. 1000 элементов)
- Для каждого батча показывать progress

**Error Handling:**
- 400: Invalid data → показать validation errors
- 401: Invalid token
- 429: Rate limit → queue и retry
- 500: Server error → retry с exponential backoff

**Rollback:**
- Если критическая ошибка после 50% обработки, предложить отменить

#### Примеры вызовов

**Пример 1: Загрузить новые цены (с подтверждением)**

```python
# Этап 1: Preview (без подтверждения)
result = manage(
    action="prices_upload",
    data=[
        {"nmId": 12345678, "price": 2999, "discount": 15},
        {"nmId": 87654321, "price": 4999, "discount": 20}
    ],
    dryRun=True  # Только проверка, без сохранения
)

# Результат:
# {
#   "status": "preview",
#   "itemsToProcess": 2,
#   "errors": [],
#   "message": "Вы собираетесь изменить цены на 2 товарах"
# }

# Этап 2: Actual upload (после явного подтверждения user'а)
result = manage(
    action="prices_upload",
    data=[
        {"nmId": 12345678, "price": 2999, "discount": 15},
        {"nmId": 87654321, "price": 4999, "discount": 20}
    ]
)
```

**Пример 2: Обновить карточки товаров**

```python
# Preview
manage(
    action="cards_update",
    data=[
        {
            "nmId": 12345678,
            "name": "Обновлённое название товара",
            "description": "Новое описание с улучшенными деталями",
            "brand": "Brand XYZ"
        }
    ],
    dryRun=True
)

# После подтверждения - actual update
manage(
    action="cards_update",
    data=[
        {
            "nmId": 12345678,
            "name": "Обновлённое название товара",
            "description": "Новое описание с улучшенными деталями",
            "brand": "Brand XYZ"
        }
    ]
)
```

---

## Workflow агента

### 3.1 Граф состояний (LangGraph)

```
┌─────────────┐
│   START     │
└──────┬──────┘
       │
       ▼
┌──────────────┐
│   ROUTER     │ ◄─── Классифицирует намерение пользователя
│ (Classifier) │      • analytics
└──────┬───────┘      • reports
       │              • products
       ▼              • feedback
┌──────────────┐      • ads
│   PLANNER    │ ◄─── Строит граф инструментов и зависимостей
│ (Orchestrate)│      • Определяет order execution
└──────┬───────┘      • Находит кэшируемые результаты
       │
       ▼
┌──────────────┐
│  EXECUTOR    │ ◄─── Выполняет инструменты в очереди
│  (Execute)   │      • Rate limit management
└──────┬───────┘      • Параллельное выполнение (где возможно)
       │              • Error handling
       ▼
┌──────────────┐
│  ANALYZER    │ ◄─── Анализирует результаты
│  (Analyze)   │      • Консолидирует результаты
└──────┬───────┘      • Выявляет аномалии
       │              • Вычисляет метрики
       ▼
┌──────────────┐
│  CONFIRMER   │ ◄─── Для WRITE операций:
│  (Confirm)   │      • Показывает preview
└──────┬───────┘      • Ждёт подтверждения user
       │              • На отказ → RESPONDER с explain
       ▼
┌──────────────┐
│  RESPONDER   │ ◄─── Форматирует ответ
│  (Respond)   │      • Структурирует данные
└──────┬───────┘      • Добавляет insights
       │              • Предлагает next actions
       ▼
┌─────────────┐
│     END     │
└─────────────┘
```

**Переходы:**
- ROUTER → PLANNER: всегда
- PLANNER → EXECUTOR: всегда
- EXECUTOR → ANALYZER: если успех
- ANALYZER → CONFIRMER: если WRITE операция
- CONFIRMER → EXECUTOR (retry) или RESPONDER: зависит от подтверждения
- EXECUTOR → RESPONDER: если READ операция
- RESPONDER → END: всегда

### 3.2 Классификация намерений

| Намерение | Инструменты | Пример запроса | Сложность | Требует cache |
|---|---|---|---|---|
| **Sales analytics** | analytics, reports | "Как продаются товары за последний месяц?" | LOW | HIGH |
| **Search performance** | analytics | "Топ поисковых запросов по товару XYZ" | LOW | HIGH |
| **Stock monitoring** | analytics, reports | "Остатки товаров на складах" | LOW | HIGH |
| **Price review** | products, reports | "Текущие цены и скидки на товар XYZ" | LOW | MEDIUM |
| **Product diagnostics** | analytics, products, reports | "Почему товар X плохо продаётся?" | HIGH | MEDIUM |
| **Financial health** | reports | "Баланс счёта и последние удержания" | LOW | LOW |
| **Ad performance** | ads, analytics | "ROI по рекламным кампаниям" | MEDIUM | MEDIUM |
| **Order management** | operations | "Новые заказы FBS" | LOW | HIGH |
| **Supply chain** | operations | "Статус поставок" | MEDIUM | MEDIUM |
| **Feedback management** | feedback | "Неотвеченные вопросы" | LOW | HIGH |
| **Content updates** | manage, products | "Обновить цены на 10 товаров" | MEDIUM | N/A |
| **Compliance check** | reports, products | "Заблокированные товары и ошибки карточек" | LOW | LOW |
| **Multi-tool analysis** | analytics + reports + products | "Полный анализ производительности бизнеса" | HIGH | HIGH |

### 3.3 Мульти-tool стратегия

#### Сценарий 1: Утренний бриф

```python
def morning_briefing(seller_id):
    """
    Получить полный обзор по бизнесу.
    Инструменты: analytics, reports, feedback, operations
    """

    # Параллельно (без зависимостей):
    [
        analytics(action="funnel_products", period=yesterday, limit=10),
        reports(action="financial_balance"),
        feedback(action="feedback_count_unanswered"),
        operations(action="orders_new_fbs")
    ]

    # Последовательно (зависимости):
    # 1. Получить top товары → 2. Анализировать их воронку → 3. Сравнить с вчерашним днём

    analytics(action="funnel_history", nmIds=top_products)

    # Результат: Структурированный отчёт
    # - Revenue за вчера
    # - Топ товары
    # - Неотвеченные отзывы
    # - Новые заказы
```

#### Сценарий 2: Анализ единиц экономики

```python
def unit_economics():
    """
    Понять прибыльность товаров.
    Инструменты: analytics, reports, products
    """

    # Шаг 1: Получить продажи
    sales = reports(action="sales_sales", period=last_30_days)

    # Шаг 2: Для каждого товара получить:
    for nmId in sales.nmIds:
        costs = products(action="tariffs_commission", nmIds=[nmId])
        revenue = analytics(action="funnel_products", nmIds=[nmId])
        returns = reports(action="financial_goods_return", nmIds=[nmId])

        # Вычислить: margin = (revenue - costs - returns) / revenue

    # Результат: Ranking товаров по маржинальности
```

#### Сценарий 3: Диагностика проблемы

```python
def diagnose_product_issue(nmId):
    """
    Когда товар "не продаётся" - найти причину.
    Инструменты: analytics, products, reports, ads
    """

    # Диагностический дерево:
    funnel = analytics(action="funnel_products", nmIds=[nmId])

    if funnel.shows == 0:
        # Проблема: товар не видят
        → products(action="cards_list", nmIds=[nmId])  # проверить карточку
        → ads(action="adverts_list")  # есть ли реклама?

    elif funnel.ctr < 2%:
        # Проблема: низкая кликабельность
        → products(action="cards_errors", nmIds=[nmId])  # ошибки в карточке
        → analytics(action="search_texts", nmIds=[nmId])  # по каким поисков попадает

    elif funnel.conversion < 5%:
        # Проблема: низкая конверсия
        → products(action="prices_list", nmIds=[nmId])  # цена адекватна?
        → reports(action="financial_goods_return", nmIds=[nmId])  # много возвратов?
        → feedback(action="feedback_list", nmIds=[nmId])  # отрицательные отзывы?

    # Результат: Конкретные рекомендации
```

### 3.4 Кэширование и Rate Limits

#### Cache TTL по инструментам

| Инструмент | Action | TTL | Cache Key |
|---|---|---|---|
| analytics | funnel_products | 1h | `analytics:funnel_products:{nmIds}:{period}` |
| analytics | search_report | 2h | `analytics:search_report:{period}` |
| analytics | stock_* | 30min | `analytics:stock_*:{nmIds}:{date}` |
| reports | financial_balance | 15min | `reports:balance:{seller_id}` |
| reports | sales_* | 2h | `reports:sales_*:{period}` |
| products | cards_list | 1h | `products:cards:{nmIds}` |
| products | prices_* | 30min | `products:prices_*:{nmIds}` |
| products | tariffs_* | 2h | `products:tariffs:*` |
| products | directory_* | 4h | `products:directory:*` |
| feedback | feedback_list | 10min | `feedback:list:{isAnswered}` |
| feedback | questions_list | 10min | `feedback:questions:{isAnswered}` |
| ads | adverts_list | 15min | `ads:adverts:{status}` |
| operations | orders_new_* | 5min | `operations:orders_new_*:{date}` |
| operations | supplies_* | 30min | `operations:supplies_*` |

#### Rate Limit Management

```python
class RateLimitedExecutor:
    """
    Управляет очередями запросов с учётом rate limits.
    """

    def __init__(self):
        self.queues = {
            'analytics': RateLimitQueue(
                requests_per_minute=3,
                min_interval_sec=20
            ),
            'reports_sales': RateLimitQueue(
                requests_per_minute=3,
                priority=HIGH
            ),
            'reports_financial': RateLimitQueue(
                requests_per_minute=2,
                priority=MEDIUM
            ),
            'products_content': RateLimitQueue(
                requests_per_minute=5
            ),
            'products_prices': RateLimitQueue(
                requests_per_minute=5
            ),
            'products_tariffs': RateLimitQueue(
                requests_per_minute=10
            ),
            'feedback_read': RateLimitQueue(
                requests_per_minute=5
            ),
            'feedback_write': RateLimitQueue(
                requests_per_minute=2,
                requires_confirmation=True
            ),
            'ads': RateLimitQueue(
                requests_per_minute=3
            ),
            'operations': RateLimitQueue(
                requests_per_minute=5
            ),
            'manage': RateLimitQueue(
                requests_per_minute=2,
                requires_confirmation=True
            )
        }

    async def execute(self, tool_name, action, params):
        """
        Выполнить запрос с соблюдением rate limits.
        """
        queue = self.queues.get(tool_name)

        # Проверить кэш
        cache_key = self._build_cache_key(tool_name, action, params)
        if cached := cache.get(cache_key):
            return cached

        # Добавить в очередь
        async with queue:
            try:
                result = await api_call(tool_name, action, params)
                cache.set(cache_key, result, ttl=self._get_ttl(tool_name, action))
                return result
            except RateLimitException as e:
                await asyncio.sleep(e.retry_after)
                return await self.execute(tool_name, action, params)

    def _get_ttl(self, tool_name, action):
        """Получить TTL для кэша"""
        ttl_map = {
            ('analytics', 'funnel_products'): 3600,
            ('analytics', 'search_report'): 7200,
            ('reports', 'financial_balance'): 900,
            # ... полная таблица
        }
        return ttl_map.get((tool_name, action), 1800)  # default 30min
```

### 3.5 Обработка ошибок

#### HTTP Error Matrix

| Error | Status | Причина | Action | Retry |
|---|---|---|---|---|
| Unauthorized | 401 | Невалидный/истёкший токен | Обновить credentials | NO |
| Forbidden | 403 | Недостаточно прав/scope | Проверить scope токена | NO |
| Bad Request | 400 | Неверные параметры | Показать validation errors | NO |
| Not Found | 404 | Ресурс не найден | Вернуть empty результат | NO |
| Conflict | 409 | Конфликт данных | Retry с exponential backoff | YES (3x) |
| Rate Limit | 429 | Превышен лимит запросов | Queue и retry через N сек | YES (adaptive) |
| Server Error | 500 | Ошибка сервера WB | Retry с exponential backoff | YES (3x) |
| Service Unavailable | 503 | WB на обслуживании | Wait и retry | YES (adaptive) |
| Timeout | - | Запрос >30 сек | Return partial results | YES (1x) |

#### Graceful Degradation Strategy

```python
async def get_sales_briefing():
    """
    Пример graceful degradation:
    Если одна часть падает, показать другие данные.
    """

    results = {}

    try:
        results['balance'] = await reports(action="financial_balance")
    except (401, 403):
        return None  # Критическая ошибка - остановить всё
    except Exception as e:
        results['balance'] = None
        log_error(e)

    try:
        results['sales'] = await reports(action="sales_sales", period=last_30_days)
    except Exception as e:
        results['sales'] = None
        log_error(e)

    try:
        results['top_products'] = await analytics(action="funnel_products", limit=10)
    except Exception as e:
        results['top_products'] = None
        log_error(e)

    # Возвращаем что-то лучше, чем ничего
    if any(v is not None for v in results.values()):
        return {
            'data': results,
            'warnings': [k for k, v in results.items() if v is None]
        }
    else:
        return None  # Все критические ошибки
```

### 3.6 Полный пример: "Почему товар X плохо продаётся?"

```python
async def diagnose_poor_selling_product(nmId: int):
    """
    Полный диагностический workflow для товара, который плохо продаётся.

    Инструменты:
    - analytics: воронка, поиск, остатки
    - products: карточка, цена, категория
    - reports: финансовое здоровье товара
    - feedback: отзывы и вопросы

    Процесс:
    1. Получить основные метрики продаж (воронка)
    2. На основе метрик — диагностировать проблему
    3. Собрать дополнительные данные по проблеме
    4. Дать рекомендации
    """

    print(f"🔍 Диагностика товара {nmId}...")

    # Этап 1: Основные метрики (параллельно)
    funnel, prices, card_info = await asyncio.gather(
        analytics(
            action="funnel_products",
            nmIds=[nmId],
            period={"start": "2026-02-07", "end": "2026-03-07"}
        ),
        products(action="prices_list", nmIds=[nmId]),
        products(action="cards_list", nmIds=[nmId])
    )

    # Анализ воронки
    shows = funnel[0]['shows']
    clicks = funnel[0]['clicks']
    orders = funnel[0]['orders']
    ctr = (clicks / shows * 100) if shows > 0 else 0
    conversion = (orders / clicks * 100) if clicks > 0 else 0

    print(f"📊 Метрики за 30 дней:")
    print(f"   Показы: {shows:,}")
    print(f"   Клики: {clicks:,} (CTR {ctr:.1f}%)")
    print(f"   Заказы: {orders:,} (Конверсия {conversion:.1f}%)")

    # Этап 2: Диагностика проблемы
    diagnostics = {
        "issues": [],
        "solutions": []
    }

    if shows < 100:
        diagnostics["issues"].append({
            "problem": "Товар редко показывается в поиске",
            "severity": "HIGH",
            "metrics": {"shows": shows}
        })
        diagnostics["solutions"].append("Проверить видимость карточки")
        diagnostics["solutions"].append("Рассмотреть рекламу (Ads)")

    elif ctr < 2.0:
        diagnostics["issues"].append({
            "problem": "Низкая кликабельность (CTR < 2%)",
            "severity": "MEDIUM",
            "metrics": {"ctr": ctr}
        })
        # Этап 3а: Дополнительная диагностика для CTR
        search_texts, card_errors = await asyncio.gather(
            analytics(action="search_texts", nmIds=[nmId]),
            products(action="cards_errors", nmIds=[nmId])
        )

        if card_errors:
            diagnostics["solutions"].append(f"Ошибки в карточке: {card_errors}")

        diagnostics["solutions"].append("Улучшить заголовок/фото/описание")
        diagnostics["solutions"].append(f"Товар найти по поисковым фразам: {search_texts[:3]}")

    elif conversion < 5.0:
        diagnostics["issues"].append({
            "problem": "Низкая конверсия (< 5%)",
            "severity": "HIGH",
            "metrics": {"conversion": conversion}
        })

        # Этап 3б: Дополнительная диагностика для конверсии
        goods_return, feedback_list = await asyncio.gather(
            reports(action="financial_goods_return", nmIds=[nmId]),
            feedback(action="feedback_list", nmIds=[nmId], isAnswered=False)
        )

        current_price = prices[0]['price'] if prices else None

        diagnostics["solutions"].append(f"Проверить цену ({current_price} ₽)")

        if goods_return and goods_return.get('returnRate', 0) > 5:
            diagnostics["issues"].append({
                "problem": f"Высокий процент возвратов ({goods_return['returnRate']}%)",
                "severity": "HIGH"
            })
            diagnostics["solutions"].append("Проверить качество")

        if feedback_list:
            negative_reviews = [f for f in feedback_list if f['rating'] < 3]
            if negative_reviews:
                diagnostics["issues"].append({
                    "problem": f"Отрицательные отзывы: {len(negative_reviews)} шт",
                    "severity": "MEDIUM"
                })
                diagnostics["solutions"].append(f"Ответить на отзывы")

    else:
        diagnostics["solutions"].append("Товар продаётся хорошо! Продолжайте в том же духе.")

    # Этап 4: Финальный отчёт
    print("\n⚠️ Выявленные проблемы:")
    for issue in diagnostics["issues"]:
        print(f"  [{issue['severity']}] {issue['problem']}")

    print("\n✅ Рекомендации:")
    for i, solution in enumerate(diagnostics["solutions"], 1):
        print(f"  {i}. {solution}")

    return diagnostics
```

**Пример вывода:**

```
🔍 Диагностика товара 12345678...

📊 Метрики за 30 дней:
   Показы: 150
   Клики: 6 (CTR 4.0%)
   Заказы: 1 (Конверсия 16.7%)

⚠️ Выявленные проблемы:
  [HIGH] Товар редко показывается в поиске
  [MEDIUM] Отрицательные отзывы: 3 шт

✅ Рекомендации:
  1. Проверить видимость карточки
  2. Рассмотреть рекламу (Ads)
  3. Ответить на отзывы
  4. Улучшить заголовок/фото/описание
```

---

## Таблица консолидации

### 24 старых инструментов → 7 новых инструментов

| # | Старый инструмент | Endpoints | Новый инструмент | Endpoints | Группировка | Примечание |
|---|---|---|---|---|---|---|
| 1 | sales_funnel_analytics | 3 | analytics | 16 | Аналитика воронки | Объединены search_analytics, stock_analytics, csv_reports |
| 2 | search_analytics | 5 | analytics | " | Поиск и отчёты | " |
| 3 | stock_analytics | 4 | analytics | " | Остатки | " |
| 4 | csv_reports_analytics | 4 | analytics | " | CSV-экспорты | " |
| 5 | sales_reports | 4 | reports | 21 | Продажи | Объединены financial, warehouse, blocked |
| 6 | financial_reports | 11 | reports | " | Финансы | " |
| 7 | warehouse_reports | 3 | reports | " | Склады | " |
| 8 | blocked_products | 2 | reports | " | Блокировки | " |
| 9 | product_cards_reader | 2 | products | 23 | Карточки | Объединены prices, tariffs, directories |
| 10 | prices_reader | 4 | products | " | Цены | " |
| 11 | tariffs_info | 5 | products | " | Тарифы | " |
| 12 | content_directories | 8 | products | " | Справочники | " |
| 13 | reviews_reader | 5 | feedback | 16 | Отзывы | Объединены questions |
| 14 | reviews_responder | 2 | feedback | " | Ответы на отзывы | " |
| 15 | questions_reader | 4 | feedback | " | Вопросы | " |
| 16 | questions_responder | 1 | feedback | " | Ответы на вопросы | " |
| 17 | ads_analytics | 8 | ads | 8 | Объявления | Самостоятельный инструмент |
| 18 | orders_monitor | 6 | operations | 27 | Заказы | Объединены supplies, promotions, returns, documents |
| 19 | supplies_monitor | 8 | operations | " | Поставки | " |
| 20 | promotions_monitor | 3 | operations | " | Акции | " |
| 21 | returns_monitor | 1 | operations | " | Возвраты | " |
| 22 | documents_reader | 4 | operations | " | Документы | " |
| 23 | prices_manager | 2 | manage | 5 | Управление ценами | Требует подтверждение |
| 24 | content_manager | 3 | manage | " | Управление контентом | Требует подтверждение |

**Итого:**
- Старая архитектура: 24 инструмента, ~107 endpoints
- Новая архитектура: 7 инструментов, ~110 endpoints
- Сокращение когнитивной нагрузки: на 71% (24→7)
- Унификация: Rate limits, Cache TTL, Error handling, Confirmation protocol

---

## Приложение А: Быстрый справочник

### По намерению → Инструмент

```
"Продажи за месяц?"                    → analytics + reports
"Баланс счёта?"                        → reports
"Почему товар не продаётся?"           → analytics + products + feedback + reports
"Новые заказы?"                        → operations
"Обновить цены"                        → manage (⚠️ requires confirmation)
"Неотвеченные отзывы?"                 → feedback
"Статистика рекламы?"                  → ads
"Характеристики категории?"            → products
"Остатки на складах?"                  → analytics (или reports)
```

### По домену → Инструменты

```
seller-analytics-api.wildberries.ru    → analytics, reports, products
statistics-api.wildberries.ru          → reports
content-api.wildberries.ru             → products, manage
discounts-prices-api.wildberries.ru    → products, manage
common-api.wildberries.ru              → products
feedbacks-api.wildberries.ru           → feedback
questions-api.wildberries.ru           → feedback
advert-api.wildberries.ru              → ads
marketplace-api.wildberries.ru         → operations
```

### Rate Limits Cheat Sheet

```
analytics              → 3 req/min (20 sec interval)
reports (sales)        → 3 req/min
reports (financial)    → 2 req/min
reports (warehouse)    → 2 req/min
products (content)     → 5 req/min
products (prices)      → 5 req/min
products (tariffs)     → 10 req/min
feedback (read)        → 5 req/min
feedback (write)       → 2 req/min ⚠️ requires confirmation
ads                    → 3 req/min
operations             → 5 req/min
manage                 → 2 req/min ⚠️ requires confirmation
```

---

## История изменений

- **v2.0** (2026-03-07): Начальный выпуск консолидированной архитектуры
  - 24 инструмента → 7 инструментов
  - LangGraph workflow
  - Rate limit management
  - User confirmation protocol
  - Graceful degradation

---

*Документ актуален на 7 марта 2026 года. Все endpoint'ы соответствуют Wildberries API v2-v5.*
