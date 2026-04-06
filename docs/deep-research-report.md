# AI-агент для помощи продавцам на маркетплейсе Wildberries с фокусом на «выживаемость»: архитектура и набор tools на базе WB OpenAPI

## Executive summary

Цель «выживаемости продавца» на Wildberries практично сводится к трём вещам: (a) не потерять возможность продавать (не уйти в блокировки/скрытия карточек/ограничения), (b) не «умереть» от кассового разрыва и накопленных удержаний/штрафов/логистических расходов, (c) удержать спрос (наличие, цена, конверсия, поиск, реклама) и репутацию (вопросы/отзывы/возвраты). Это можно превратить в систему раннего предупреждения и набор действий, которые AI‑агент предлагает менеджеру/продавцу, опираясь на регулярную телеметрию из WB API.

В отчёте предложены около 8 инструментов (tools) агента, в приоритете — чтение данных (GET) и аналитика продавца; там, где сама аналитика выдаётся через POST (типично для «отчётов/витрин» в Analytics), это явно отмечено. Каждый tool привязан к конкретным эндпоинтам, ограничениям (лимитам, периодам/окнам данных, подпискам), схемам входов/выходов и типовым ошибкам, а также к измеримым метрикам успеха (SLO/бизнес‑метрики).

Ключевая идея оркестрации: агент работает как «диагност + диспетчер»: он выбирает нужный tool под задачу, соблюдает rate limits (token bucket + заголовки X‑Ratelimit‑*), нормализует данные в единую модель «SKU ↔ nmId ↔ склад ↔ кампания ↔ событие», считает риск‑сигналы (out‑of‑stock, падение конверсии, рост возвратов, блокировки/скрытия, перерасход рекламы, ценовой карантин), и выдаёт рекомендации с обоснованием ссылками на факты из API.

## Контекст и принципы проектирования агента

### Что считать «выживаемостью» и какие сигналы раннего предупреждения нужны

В терминах продуктовой аналитики «выживаемость продавца» удобно операционализировать как: непрерывность продаж (нет критических блокировок), устойчивость юнит‑экономики (комиссии/логистика/хранение/возвраты/удержания не «съедают» маржу), устойчивость спроса (поиск/реклама/конверсия/наличие), и сервис/репутация (скорость ответов на вопросы/отзывы, контроль заявок на возврат). В WB API этим соответствуют разные «витрины» данных: Statistics (оперативные продажи/заказы/остатки), Analytics and Data (воронка, поиск по вашим товарам, отчёт по остаткам), Reports (скрытые товары, возвраты продавцу, удержания/штрафы/логистика, платное хранение/приёмка), Promotion (рекламные кампании и статистика), Customer Communication (вопросы/отзывы/заявки на возврат).

### Ограничения платформы, влияющие на дизайн

1) **Rate limits**: WB API использует token bucket, а по многим методам лимиты очень «узкие» (например 1 запрос/минуту в статистике продаж/заказов/остатков). Агент должен планировать частоты вызовов, кэшировать, уметь «догружать инкрементом» и уважать burst/interval из документации; в ответах присутствуют `X‑Ratelimit‑Remaining`, а при `429` — `X‑Ratelimit‑Retry/Reset/Limit`.

2) **Окна доступности данных**:  
- отчёты Statistics по заказам/продажам обновляются каждые 30 минут и хранятся не более 90 дней; это важно для долгой истории — её нужно складывать у себя.  
- «Щёлкающие» аналитические отчёты часто имеют ограничения по периоду (7 дней, 31 день, 365 дней) и/или хранятся ограниченное время (пример: отчёт остатков по складам хранится 2 часа после готовности). 
- заявки на возврат покупателей в returns-api возвращаются за текущие 14 дней.

3) **Авторизация и категории токенов**: токен кладётся в заголовок `Authorization`, валиден 180 дней; категория токена должна соответствовать категории API‑метода, иначе будут `401/403`. Также встречается `402 Payment required` (в документации объясняется как недостаток средств на балансе сервиса из каталога решений) и `403` в том числе при отсутствии подписки Jam для некоторых методов.

4) **Смещение часовых зон и форматов дат**: в Statistics для `dateFrom` используется RFC3339, причём время в московском часовом поясе (UTC+3); в других модулях часто используются `YYYY‑MM‑DD` без времени. Агент должен нормализовать в единый тайм‑стандарт (например UTC в хранилище + локализация на вывод).

## Инструменты агента

Ниже — 8 tools. В каждом tool: цель и ценность для выживаемости, приоритет, метрики успеха, эндпоинты (с ссылками на документацию), параметры и примеры запросов/ответов, а также входы/выходы tool, валидация и обработка ошибок.

### Инструмент новостей

**Цель.** Получить базовую «визитку продавца» и включить мониторинг изменений/новостей.

**Приоритет внедрения.** P0 (первым).  

**Эндпоинты WB OpenAPI (основные).**
- `GET /api/v1/seller-info` — информация о продавце.  
- `GET /api/communications/v2/news` — новости кабинета продавца (раннее обнаружение изменений правил/методов).  

**Авторизация и лимиты.** `HeaderApiKey` (токен в `Authorization`), а лимиты зависят от метода и указаны в документации; общая механика лимитов и заголовков `X‑Ratelimit-*` описана в General → Rate Limits.

**Пример запросов и ответов.**

*Seller info (`/api/v1/seller-info`):*
```bash
curl -sS -X GET \
  'https://common-api.wildberries.ru/api/v1/seller-info' \
  -H 'Authorization: <WB_TOKEN>'
```

*News (`/api/communications/v2/news`):*
```bash
curl -sS -X GET \
  'https://common-api.wildberries.ru/api/communications/v2/news' \
  -H 'Authorization: <WB_TOKEN>'
```
Документация показывает, что модуль General предназначен в том числе для получения новостей кабинета и общей информации о продавце.

**Параметры tool (входы/выходы).**

*Входы*:
- `check_news` (bool) — тянуть ли новости.
- `locale` (string, optional) — если метод поддерживает локализацию (в General это зависит от конкретного метода).

*Выходы (нормализованная модель)*:
```json
{
  "connectivity": {"ok": true, "checked_at": "2026-03-07T10:00:00Z"},
  "seller": {"seller_id": "…", "name": "…", "country": "…"},
  "news": [{"id": 123, "date": "2026-03-01T12:00:00Z", "header": "…"}],
  "limits": {"x_ratelimit_remaining": 5}
}
```
Модель `limits` опирается на заголовки `X‑Ratelimit‑Remaining` и связанные заголовки при `429`.

**Валидация и обработка ошибок.**
- `401 Unauthorized`: токен отсутствует/просрочен/неправильный или не совпадает категория.  
- `403 Access denied`: доступ к методу заблокирован или нужно проверить подписку Jam для методов, где она обязательна (для некоторых аналитических витрин).  
- `429 Too many requests`: читать `X‑Ratelimit‑Retry/Reset/Limit`, делать backoff, уважать interval/burst.  
- Политика ретраев: для `5xx` — экспоненциальная пауза; для `429` — пауза минимум `X‑Ratelimit‑Retry`; для `400/403` — ретраи бессмысленны без изменения параметров/доступов.

---

### Инструмент оперативного мониторинга заказов и продаж

**Цель.** Получать «пульс» бизнеса: новые заказы, продажи и возвраты на уровне строк (1 строка = 1 единица), чтобы быстро заметить падение спроса, всплеск отмен/возвратов, проблемы с оплатой.

**Ценность для выживаемости.** Быстрое обнаружение провала спроса/качества/наличия — это самые ранние сигналы «вылета» продавца (кассовый разрыв, рост возвратов, ухудшение рейтингов). Отчёты обновляются каждые 30 минут и подходят для оперативного мониторинга; для точной финансовой сверки Wildberries подчёркивает, что эти данные предварительные и рекомендует «details for the realization reports».

**Приоритет внедрения.** P0.  

**Примерные метрики успеха.**
- Детект падения заказов/продаж (например −30% к медиане 7 дней) в течение 60 минут.  
- Доля пропущенных событий (дыр в `lastChangeDate`‑инкременте) ≈ 0.  
- Время подготовки ежедневного отчёта «вчера» < 5 минут при лимитах 1 req/min.

**Эндпоинты WB OpenAPI.**
- `GET https://statistics-api.wildberries.ru/api/v1/supplier/orders` — заказы.  
- `GET https://statistics-api.wildberries.ru/api/v1/supplier/sales` — продажи и возвраты.  

**Ключевые ограничения.**
- Обновление: каждые 30 минут.  
- Хранение: не более 90 дней.  
- Лимит запросов: 1 запрос/мин на аккаунт продавца для каждого метода.  
- Пагинации нет, вместо неё — инкрементальная догрузка по `dateFrom` + ограничение ~80k строк (для `flag=0`).

**Требуемые параметры.**
- `dateFrom` (required, RFC3339 или дата) — для инкрементальной выгрузки, время в UTC+3 (МСК).  
- `flag` (optional, default 0):
  - `0`: вернуть строки с `lastChangeDate >= dateFrom` (инкремент).  
  - `1`: вернуть все строки за дату `dateFrom` (время не важно).  

**Примеры запросов и ответов.**

*Orders — инкрементальная догрузка:*
```bash
curl -sS -X GET \
  'https://statistics-api.wildberries.ru/api/v1/supplier/orders?dateFrom=2026-03-06T00:00:00' \
  -H 'Authorization: <WB_TOKEN>'
```

*Фрагмент ответа (пример из документации):*
```json
[
  {
    "date": "2022-03-04T18:08:31",
    "lastChangeDate": "2022-03-06T10:11:07",
    "warehouseName": "Подольск",
    "warehouseType": "Склад продавца",
    "countryName": "Россия",
    "regionName": "Московская",
    "supplierArticle": "12345",
    "nmId": 1234567,
    "barcode": "123453559000",
    "isCancel": true,
    "cancelDate": "2022-03-09T00:00:00",
    "srid": "11.rf9ef11fce1684117b0nhj96222982382.3.0"
  }
]
```


*Sales — продажи и возвраты (та же схема `dateFrom/flag`):*
```bash
curl -sS -X GET \
  'https://statistics-api.wildberries.ru/api/v1/supplier/sales?dateFrom=2026-03-06&flag=1' \
  -H 'Authorization: <WB_TOKEN>'
```

*Фрагмент ответа (пример из документации):*
```json
[
  {
    "date": "2022-03-04T18:08:31",
    "lastChangeDate": "2022-03-06T10:11:07",
    "warehouseName": "Подольск",
    "supplierArticle": "12345",
    "nmId": 1234567,
    "isCancel": true,
    "finishedPrice": 1145,
    "priceWithDisc": 1547,
    "forPay": 1284.01,
    "saleID": "S9993700024",
    "srid": "11.rf9ef11fce1684117b0nhj96222982382.3.0"
  }
]
```


**Параметры tool (входы/выходы).**

*Входы*:
- `date_from` (datetime|string) — старт инкремента.
- `mode` (`"incremental"`|`"daily_snapshot"`) → маппится на `flag=0/1`.
- `stream` (`"orders"`|`"sales"`).
- `max_rows_target` (int) — внутренний лимит; если близко к 80k, просить догрузку «страницами» через обновление `dateFrom=lastChangeDate последней строки`.  

*Выходы* (нормализованно):
```json
{
  "stream": "sales",
  "watermark_lastChangeDate": "2026-03-06T12:30:00+03:00",
  "rows": [{"nmId": 123, "srid": "...", "qty": 1, "finishedPrice": 1145, "isCancel": false}],
  "quality": {"delayed_fields_possible": ["finishedPrice", "priceWithDisc", "forPay"]}
}
```
Про «возможные нули/асинхронное заполнение до 24 часов» и предварительный характер полей в sales‑отчёте WB предупреждает прямо в описании.

**Ошибки и исключения.**
- `429` при превышении 1 req/min: планировщик обязан сериализовать запросы и хранить очередь.  
- `400 Bad request`: чаще всего неверный формат `dateFrom`.  
- `402 Payment required`: системно в WB API трактуется как проблема баланса сервиса из каталога, поэтому агент должен различать: «продавец» vs «подключённый сервис» (если вы выступаете как сервис).

---

### Инструмент контроля остатков и предотвращения out‑of‑stock

**Цель.** Управлять риском отсутствия товара: видеть остатки по складам и «в пути», оценивать дефициты, рассчитывать точки заказа/план пополнения.

**Ценность для выживаемости.** Out‑of‑stock — прямой убийца выручки и позиций. WB отдельно предупреждает, что статистический отчёт `supplier/stocks` может обновляться с задержкой и не рекомендован для «оперативного переключения» логистики; вместо него предлагается отчёт остатков по складам через генерацию задачи (warehouse_remains).

**Приоритет внедрения.** P0 (связано с выручкой и рекламой).  

**Примерные метрики успеха.**
- Доля SKU в статусе дефицита (или «остаток < D дней продаж») снижается на X%.  
- «Lost orders» (упущенные заказы) по инвентарной аналитике — вниз на X%. (Поля `lostOrdersCount/lostOrdersSum` встречаются в stocks‑аналитике, поэтому агент может использовать их как KPI эффективности пополнения.)  
- Время реакции на OOS‑событие: < 2 часа (учитывая хранение отчёта 2 часа и лимиты).

**Эндпоинты WB OpenAPI.**
- Быстрый «срез» статистики складов WB:
  - `GET https://statistics-api.wildberries.ru/api/v1/supplier/stocks`  
- Рекомендуемый отчёт остатков по складам WB (Analytics → Reports):
  - `GET https://seller-analytics-api.wildberries.ru/api/v1/warehouse_remains` (создать задачу)  
  - `GET https://seller-analytics-api.wildberries.ru/api/v1/warehouse_remains/tasks/{task_id}/status` (статус)  
  - `GET https://seller-analytics-api.wildberries.ru/api/v1/warehouse_remains/tasks/{task_id}/download` (скачать отчёт)  

**Ограничения и лимиты.**
- `supplier/stocks`: 1 req/min, лимит ~60k строк на ответ и догрузка через `dateFrom=lastChangeDate` последней строки; истории нет, только «реал‑тайм».  
- `warehouse_remains`: отчёт хранится 2 часа; лимиты на создание задачи — 1 req/min, статус — 1 req/5s, скачивание — 1 req/min.  

**Требуемые параметры.**

*Для `supplier/stocks`:*
- `dateFrom` (required, RFC3339/дата).  

*Для `warehouse_remains` (создание задачи):*
- Параметры группировки (`groupByBrand/groupBySubject/groupBySa/groupByNm/groupByBarcode/groupBySize`) — bool.  
- Фильтры (`filterPics`, `filterVolume`) — int со значениями из документации (например `filterPics=-1/0/1`, `filterVolume=-1/0/3`).  
- `locale` (default `ru`) — язык полей.  

**Примеры запросов и ответов.**

*Statistics stocks (`supplier/stocks`):*
```bash
curl -sS -X GET \
  'https://statistics-api.wildberries.ru/api/v1/supplier/stocks?dateFrom=2019-06-20' \
  -H 'Authorization: <WB_TOKEN>'
```

*Фрагмент ответа (пример из документации):*
```json
[
  {
    "lastChangeDate": "2023-07-05T11:13:35",
    "warehouseName": "Краснодар",
    "supplierArticle": "443284",
    "nmId": 1439871458,
    "barcode": "2037401340280",
    "quantity": 33,
    "inWayToClient": 1,
    "inWayFromClient": 0,
    "quantityFull": 34
  }
]
```


*Создание warehouse_remains отчёта:*
```bash
curl -sS -X GET \
  'https://seller-analytics-api.wildberries.ru/api/v1/warehouse_remains?locale=ru&groupByNm=true&groupByBarcode=true' \
  -H 'Authorization: <WB_TOKEN>'
```

*Ответ (пример из документации):*
```json
{
  "data": { "taskId": "219eaecf-e532-4bd8-9f15-8036ec1b042d" }
}
```


*Проверка статуса:*
```bash
curl -sS -X GET \
  'https://seller-analytics-api.wildberries.ru/api/v1/warehouse_remains/tasks/219eaecf-e532-4bd8-9f15-8036ec1b042d/status' \
  -H 'Authorization: <WB_TOKEN>'
```

*Ответ (пример из документации):*
```json
{
  "data": { "id": "cad56ec5-91ec-43a2-b5e8-efcf244cf309", "status": "done" }
}
```


*Скачивание отчёта:*
```bash
curl -sS -X GET \
  'https://seller-analytics-api.wildberries.ru/api/v1/warehouse_remains/tasks/219eaecf-e532-4bd8-9f15-8036ec1b042d/download' \
  -H 'Authorization: <WB_TOKEN>'
```

*Фрагмент ответа (пример из документации):*
```json
[
  {
    "brand": "Wonderful",
    "subjectName": "Фотоальбомы",
    "vendorCode": "41058/прозрачный",
    "nmId": 183804172,
    "barcode": "2037031652319",
    "techSize": "0",
    "volume": 1.33,
    "warehouses": [
      {"warehouseName": "Всего находится на складах", "quantity": 267},
      {"warehouseName": "Коледино", "quantity": 133}
    ]
  }
]
```


**Параметры tool (входы/выходы).**

*Входы*:
- `inventory_source` (`"fast_stats"`|`"warehouse_remains"`) — выбирать источник.
- `group_by` (object of bools) — маппинг на параметры `groupBy*`.
- `filters` (object) — `filterPics/filterVolume`.
- `locale` (string).  
- `target_days_of_cover` (int) — целевой «дней запаса» для рекомендаций (это бизнес‑параметр, не параметр API).

*Выходы*:
```json
{
  "snapshot_date": "2026-03-07",
  "items": [
    {
      "nmId": 183804172,
      "on_hand_total": 267,
      "in_transit_to_clients": 14,
      "in_transit_returns": 4,
      "risk": {"oos_probability_7d": 0.32, "status": "warning"}
    }
  ]
}
```

**Ошибки и обработка исключений.**
- `404 Not found` по status/download: неправильный `task_id` или отчёт «протух» (хранение 2 часа).  
- `204 No data`: отчёт сформирован, но данных нет — агент должен трактовать как валидный результат, а не «ошибку».  
- `429`: особенно критично для `download` (1 req/min) — агент должен объединять запросы и избегать частого скачивания.

---

### Инструмент аналитики воронки продаж по карточкам

**Цель.** Диагностировать «почему упали продажи» на уровне карточек: просмотры → корзина → заказ → выкуп/отмена; сравнивать периоды, находить карточки с провалом конверсии, падением выкупа или ростом отмен.

**Ценность для выживаемости.** Это ранний сигнал проблем с контентом/ценой/наличием/логистикой: снижение `openCount/cartCount/orderCount/buyoutPercent` и рост отмен почти всегда предшествуют падению выручки. WB указывает, что отчёт обновляется раз в час и что выкупы/отмены/возвраты атрибутируются дню заказа (важно для интерпретации).

**Приоритет внедрения.** P1 (после «пульса» продаж и остатков).  

**Примерные метрики успеха.**
- Рост конверсии `open→cart` и `cart→order` на выбранных SKU на X% за 4–8 недель. Поля конверсий возвращаются в отчётах.  
- Снижение доли карточек с отрицательной динамикой `orderCountDynamic` и `buyoutPercent` на X%.  
- SLA диагностики падения: агент выдаёт разбор «что изменилось» в течение 2–3 минут после получения данных (лимиты 3 req/min).

**Эндпоинты WB OpenAPI (Sales Funnel).**
- `POST https://seller-analytics-api.wildberries.ru/api/analytics/v3/sales-funnel/products` — статистика карточек за период + сравнение.  
- `POST https://seller-analytics-api.wildberries.ru/api/analytics/v3/sales-funnel/products/history` — история по дням/неделям (максимум последняя неделя).  
- `POST https://seller-analytics-api.wildberries.ru/api/analytics/v3/sales-funnel/grouped/history` — история по дням/неделям, сгруппировано по предметам/брендам/лейблам (ограничение: произведение количества фильтров ≤ 16).  

**Ограничения и лимиты.**
- Лимит: 3 запроса/мин (burst 3, interval 20s). 
- `products`: максимум 365 дней.  
- `products/history` и `grouped/history`: максимум последняя неделя.

**Требуемые параметры (ключевое).**

*products (per period)*:
- `selectedPeriod {start,end}` (required).  
- `pastPeriod {start,end}` (optional) — период сравнения.  
- Фильтры: `nmIds`, `brandNames`, `subjectIds`, `tagIds` (могут быть пустыми массивами).  
- Пагинация: `limit`, `offset`.  

*products/history*:
- `selectedPeriod` (required), `nmIds` (required, 1..20), `aggregationLevel` (`day|week`).

**Примеры запросов и ответов.**

*products (per period):*
```bash
curl -sS -X POST \
  'https://seller-analytics-api.wildberries.ru/api/analytics/v3/sales-funnel/products' \
  -H 'Authorization: <WB_TOKEN>' \
  -H 'Content-Type: application/json' \
  -d '{
    "selectedPeriod": {"start":"2024-06-01","end":"2024-07-01"},
    "pastPeriod": {"start":"2024-05-01","end":"2024-06-01"},
    "nmIds":[1234567],
    "brandNames":[],
    "subjectIds":[],
    "tagIds":[],
    "skipDeletedNm": false,
    "orderBy": {"field":"openCard","mode":"asc"},
    "limit": 50,
    "offset": 0
  }'
```

*Фрагмент ответа (пример из документации, сокращено до ключевых полей):*
```json
{
  "data": {
    "products": [
      {
        "product": {
          "nmId": 268913787,
          "title": "Кроссовки для бега",
          "vendorCode": "12345456",
          "brandName": "Demix",
          "subjectId": 105,
          "subjectName": "Кроссовки",
          "productRating": 4.5,
          "feedbackRating": 4
        },
        "statistic": {
          "selected": {"openCount": 45, "cartCount": 34, "orderCount": 19, "buyoutPercent": 35},
          "comparison": {"openCountDynamic": 10, "orderCountDynamic": -100}
        }
      }
    ],
    "currency": "RUB"
  }
}
```


*products/history:*
```bash
curl -sS -X POST \
  'https://seller-analytics-api.wildberries.ru/api/analytics/v3/sales-funnel/products/history' \
  -H 'Authorization: <WB_TOKEN>' \
  -H 'Content-Type: application/json' \
  -d '{
    "selectedPeriod": {"start":"2024-10-21","end":"2024-10-27"},
    "nmIds":[268913787],
    "skipDeletedNm": true,
    "aggregationLevel": "day"
  }'
```

*Ответ (пример из документации):*
```json
[
  {
    "product": {"nmId": 268913787, "title": "Кроссовки для бега", "vendorCode": "12345456"},
    "history": [
      {"date":"2024-10-23","openCount":45,"cartCount":34,"orderCount":19,"buyoutPercent":35}
    ],
    "currency": "RUB"
  }
]
```


**Параметры tool (входы/выходы).**

*Входы*:
- `nm_ids` (array<int>) — список nmId для фокуса (или пусто для «все карточки», где поддерживается).  
- `selected_period`, `past_period` (date range).  
- `grouping` (`"none"|"by_brand_subject_tag"`) → выбор `products` vs `grouped/history`.  
- `aggregation_level` (`day|week`) — где применимо.

*Выходы*:
```json
{
  "cards": [
    {
      "nmId": 268913787,
      "metrics": {"open": 45, "cart": 34, "orders": 19, "buyoutPercent": 35},
      "deltas": {"orders": -0.3},
      "diagnosis": ["падение заказов при стабильных просмотрах → проблема цены/наличия"],
      "recommended_actions": ["проверить остатки", "проверить цену/скидку", "проверить рекламу"]
    }
  ]
}
```

**Ошибки и исключения.**
- `402 Payment required` и `403 Access denied` — проверка подписки/доступа, так как некоторые отчёты в Analytics привязаны к Jam (в документации это явно указано для ряда «длинных» отчётов). 
- `400` при неверных периодах/массивах (`nmIds` > 20 в history и др.). 
- Управление лимитом (3 req/min): объединять запросы по batch, избегать фан‑аута «по каждой карточке».

---

### Инструмент аналитики поиска по вашим товарам

**Цель.** Понять, по каким запросам находят ваши товары и почему падает/растёт видимость: кластеры запросов, позиции, частоты, динамика, вклад в заказы.

**Ценность для выживаемости.** Для многих категорий сильное падение поиска ⇒ падение заказов ⇒ рост рекламных расходов ⇒ кассовые риски. Этот tool переводит «поиск» в управляемые действия: какие запросы дают заказы, где вы просели в медианной/средней позиции, какие группы товаров (brand/subject/tag) деградируют.

**Приоритет внедрения.** P1 (после «пульса», остатков и базовой воронки).  

**Метрики успеха.**
- Рост доли запросов, где `avgPosition` в кластере 1–100 (или улучшение `medianPosition`) для топ‑SKU.  
- Рост заказов по top‑search‑texts на X% при неизменных расходах на рекламу (в связке с tool рекламы).  
- Снижение времени реакции на «просадку позиции» до < 24 часов.

**Критичное ограничение: подписка Jam.** WB прямо указывает, что методы «Search Queries for Your Items» доступны только с подпиской Jam.

**Эндпоинты WB OpenAPI (Search Queries for Your Items).**
- `POST https://seller-analytics-api.wildberries.ru/api/v2/search-report/report` — «главная» (основная витрина).  
- `POST https://seller-analytics-api.wildberries.ru/api/v2/search-report/table/groups` — пагинация по группам.  
- `POST https://seller-analytics-api.wildberries.ru/api/v2/search-report/table/details` — пагинация по товарам внутри группы.  
- `POST https://seller-analytics-api.wildberries.ru/api/v2/search-report/product/search-texts` — топ поисковых текстов по товару (`limit` max 30, для тарифа Advanced — до 100).  
- `POST https://seller-analytics-api.wildberries.ru/api/v2/search-report/product/orders` — заказы и позиции по выбранным search texts (макс. период 7 дней).  

**Лимиты.** На уровне модуля встречается лимит 3 запроса/мин.

**Требуемые параметры (фрагмент, т.к. тело большое).**
- Для `/search-report/report`: `currentPeriod`, `pastPeriod`, фильтры `nmIds/subjectIds/brandNames/tagIds`, `positionCluster`, `orderBy`, `limit/offset`; также `includeSubstitutedSKUs/includeSearchTexts` (не могут оба быть `false`).  
- Для `/product/orders`: `period` (макс 7 дней), `nmId`, `searchTexts` (1..30, для Advanced — 100).  

**Пример запросов и ответов.**

*Основной отчёт `/search-report/report`:*
```bash
curl -sS -X POST \
  'https://seller-analytics-api.wildberries.ru/api/v2/search-report/report' \
  -H 'Authorization: <WB_TOKEN>' \
  -H 'Content-Type: application/json' \
  -d '{
    "currentPeriod": {"start":"2024-02-10","end":"2024-02-10"},
    "pastPeriod": {"start":"2024-02-08","end":"2024-02-08"},
    "nmIds":[162579635,166699779],
    "subjectIds":[32,64],
    "brandNames":["Adidas","Nike"],
    "tagIds":[3,5,6],
    "positionCluster":"all",
    "orderBy":{"field":"avgPosition","mode":"asc"},
    "includeSubstitutedSKUs": true,
    "includeSearchTexts": true,
    "limit": 150,
    "offset": 0
  }'
```

*Фрагмент ответа (пример из документации):*
```json
{
  "data": {
    "groups": [
      {
        "subjectName": "Phones",
        "subjectId": 50,
        "brandName": "Apple",
        "tagName": "phones",
        "tagId": 65,
        "metrics": {
          "avgPosition": {"current": 5, "dynamics": 50},
          "orders": {"current": 5, "dynamics": 50}
        }
      }
    ]
  }
}
```


*Топ запросов по товару `/product/search-texts`:*
```bash
curl -sS -X POST \
  'https://seller-analytics-api.wildberries.ru/api/v2/search-report/product/search-texts' \
  -H 'Authorization: <WB_TOKEN>' \
  -H 'Content-Type: application/json' \
  -d '{
    "nmId": 211131895,
    "limit": 30,
    "topOrderBy": "orders"
  }'
```
Ограничения `limit` зависят от тарифа и описаны в документации.

*Заказы и позиции по выбранным запросам `/product/orders`:*
```bash
curl -sS -X POST \
  'https://seller-analytics-api.wildberries.ru/api/v2/search-report/product/orders' \
  -H 'Authorization: <WB_TOKEN>' \
  -H 'Content-Type: application/json' \
  -d '{
    "period": {"start":"2024-02-10","end":"2024-02-16"},
    "nmId": 211131895,
    "searchTexts": ["костюм","костюм женский"]
  }'
```

*Фрагмент ответа (пример из документации):*
```json
{
  "data": {
    "total": [{"dt":"2024-02-10","avgPosition":10,"orders":20}],
    "items": [
      {
        "text":"string",
        "frequency":0,
        "dateItems":[{"dt":"2024-02-10","avgPosition":10,"orders":20}]
      }
    ]
  }
}
```


**Параметры tool (входы/выходы).**

*Входы*:
- `current_period`, `past_period` (date range; ограничение по длине периода зависит от конкретного метода).  
- `filters` (nmIds, subjectIds, brandNames, tagIds).  
- `position_cluster` (`all|firstHundred|secondHundred|below`).  
- `pagination` (`limit/offset`).  

*Выходы*:
```json
{
  "groups": [
    {
      "subjectId": 50,
      "brandName": "Apple",
      "tagId": 65,
      "avgPosition": {"current": 5, "dynamics": 50},
      "orders": {"current": 5, "dynamics": 50},
      "insight": "падение видимости при росте частоты → усилилась конкуренция"
    }
  ],
  "alerts": [{"type":"rank_drop","severity":"high","nmId":211131895,"query":"костюм"}]
}
```

**Ошибки и исключения.**
- `403/402` при отсутствии доступа/подписки Jam.  
- Валидация: `includeSubstitutedSKUs` и `includeSearchTexts` не могут обе быть `false`.  
- `429`: лимит 3/min означает, что агент должен «сжимать» запросы (например, один запрос на группу вместо 100 запросов на SKU).

---

### Инструмент аналитики рекламных кампаний и эффективности продвижения

**Цель.** Управлять риском «сгореть на рекламе»: мониторить список кампаний, бюджеты/баланс, эффективность (показы, клики, CPC/CTR, заказы), выявлять кампании‑убийцы маржи и кампании‑драйверы выручки.

**Ценность для выживаемости.** На маркетплейсах реклама — частая причина кассовых разрывов: рост ставок и расходов без пропорционального выкупа. WB указывает, что Campaigns Statistics (`/adv/v3/fullstats`) возвращает статистику для кампаний (до 50 ids) на период до 31 дня. Это достаточно для контроля ROAS/CPA и пересборки портфеля кампаний.

**Приоритет внедрения.** P1 (особенно если продавец активен в рекламе).  

**Метрики успеха.**
- Снижение доли кампаний с отрицательным вкладом (условно: spend растёт, orders не растут) на X%.  
- ROAS / cost‑per‑order улучшение на X% по основной группе SKU (в связке с Sales/Orders и воронкой).
- Авто‑детект «заканчивается бюджет/баланс» заранее (допустим за 24 часа, зависит от скорости трат).

**Эндпоинты WB OpenAPI (Promotion).**
- `GET https://advert-api.wildberries.ru/adv/v1/promotion/count` — списки кампаний по типам/статусам. 
- `GET https://advert-api.wildberries.ru/api/advert/v2/adverts` — информация о кампаниях (фильтры: `ids`, `statuses`, `payment_type`). 
- `GET https://advert-api.wildberries.ru/adv/v1/balance` — баланс/неттинг/бонусы.
- `GET https://advert-api.wildberries.ru/adv/v1/budget?id=...` — бюджет кампании.
- `GET https://advert-api.wildberries.ru/adv/v3/fullstats?ids=...&beginDate=...&endDate=...` — статистика кампаний (до 31 дня, до 50 ids).  

**Лимиты (важное).**
- `/adv/v3/fullstats`: 3 запроса/мин (interval 20s, burst 1).  
- `/adv/v1/balance`: 1 запрос/сек (burst 5).
- `/api/advert/v2/adverts` и `/adv/v1/promotion/count`: 5 запросов/сек (interval 200ms, burst 5). 

**Требуемые параметры.**
- `/adv/v3/fullstats`: `ids` (required, строка с CSV id, max 50), `beginDate` и `endDate` (required, date, max 31 день).  
- `/adv/v1/budget`: `id` (required).
- `/api/advert/v2/adverts`: `ids` (optional, max 50), `statuses` (optional), `payment_type` (optional). 

**Примеры запросов и ответов.**

*Список кампаний:*
```bash
curl -sS -X GET \
  'https://advert-api.wildberries.ru/adv/v1/promotion/count' \
  -H 'Authorization: <WB_TOKEN>'
```

*Ответ (пример из документации):*
```json
{
  "adverts": [
    {
      "type": 9,
      "status": 8,
      "count": 3,
      "advert_list": [
        {"advertId": 6485174, "changeTime": "2023-05-10T12:12:52.676254+03:00"}
      ]
    }
  ],
  "all": 3
}
```


*Статистика кампаний fullstats:*
```bash
curl -sS -X GET \
  'https://advert-api.wildberries.ru/adv/v3/fullstats?ids=22161678,28449281&beginDate=2025-09-07&endDate=2025-09-08' \
  -H 'Authorization: <WB_TOKEN>'
```

*Фрагмент ответа (пример из документации):*
```json
[
  {
    "advertId": 22161678,
    "atbs": 9,
    "clicks": 139,
    "cpc": 4.76,
    "ctr": 10.12,
    "orders": 27,
    "days": [
      {"date": "2025-09-07"}
    ]
  }
]
```


*Баланс рекламы:*
```bash
curl -sS -X GET \
  'https://advert-api.wildberries.ru/adv/v1/balance' \
  -H 'Authorization: <WB_TOKEN>'
```

*Ответ (пример из документации):*
```json
{
  "balance": 11083,
  "net": 0,
  "bonus": 15187,
  "cashbacks": [{"sum": 10672, "percent": 50, "expiration_date": "2026-04-17T10:46:02.176174Z"}]
}
```


**Параметры tool (входы/выходы).**

*Входы*:
- `campaign_ids` (array<int>) — до 50 на один запрос полной статистики.  
- `date_from`, `date_to` (date, max 31 день).  
- `include_balance` (bool), `include_budget` (bool).  
- `statuses`, `payment_type` — фильтры. 

*Выходы*:
```json
{
  "campaigns": [
    {
      "advertId": 22161678,
      "kpis": {"clicks": 139, "orders": 27, "cpc": 4.76, "ctr": 10.12},
      "diagnosis": "CTR высокий, но заказов мало → проверить цену/наличие/карточку",
      "risk": {"budget_depletion": "medium"}
    }
  ],
  "wallet": {"balance": 11083, "bonus": 15187}
}
```

**Ошибки и обработка исключений.**
- `400` при превышении max 50 ids или периода > 31 дня.  
- `429` при несоблюдении burst=1 на fullstats — агент должен «пакетировать» запросы и ставить очередь.

---

### Инструмент “Voice of Customer”: отзывы, вопросы и заявки на возврат покупателей

**Цель.** Поддерживать репутацию и снижать возвраты: мониторить непросмотренные вопросы/отзывы, список отзывов/вопросов с пагинацией, и заявки на возврат покупателей за 14 дней.

**Ценность для выживаемости.** Медленные ответы и игнор возвратов ухудшают рейтинг карточек и снижают конверсию; кроме того, рост возвратов напрямую давит на экономику. WB прямо рекомендует отвечать в чатах в течение 10 дней (в описании Buyers Chat), а модуль Feedbacks and Questions имеет строгие лимиты (3 req/sec).

**Приоритет внедрения.** P1 (для продавцов с заметным объёмом отзывов/возвратов).  

**Метрики успеха.**
- Среднее время ответа на вопросы/отзывы (SLA) — целевое < 24 часов (как продуктовая цель; API даёт данные для измерения).  
- Снижение доли неотвеченных отзывов/вопросов (по `/count-unanswered`) до целевого порога.  
- Снижение доли возвратных заявок в статусах «под рассмотрением» дольше N часов (по `dt_update` в claims).

**Эндпоинты WB OpenAPI (Customer Communication).**

*Feedbacks & Questions (токен категории Feedbacks and Questions):*
- `GET https://feedbacks-api.wildberries.ru/api/v1/new-feedbacks-questions` — есть ли новые.  
- `GET https://feedbacks-api.wildberries.ru/api/v1/questions/count-unanswered` — число неотвеченных вопросов.  
- `GET https://feedbacks-api.wildberries.ru/api/v1/feedbacks/count-unanswered` — число неотвеченных отзывов.  
- `GET https://feedbacks-api.wildberries.ru/api/v1/feedbacks` — список отзывов (пагинация `take/skip`, фильтр `isAnswered`).  
- `GET https://feedbacks-api.wildberries.ru/api/v1/questions` — список вопросов (аналогично; в документации указано ограничение до 10 000 вопросов на запрос).  

*Buyers Returns (токен категории Buyers returns):*
- `GET https://returns-api.wildberries.ru/api/v1/claims` — заявки на возврат за 14 дней (параметры `is_archive`, `limit`, `offset`, фильтры по `id/nm_id`).  
- `PATCH https://returns-api.wildberries.ru/api/v1/claim` — ответ на заявку (не GET, но жизненно важно для процесса; действие выбирается из массива `actions` в response claims).  

**Лимиты.**
- Feedbacks & Questions: 3 req/sec (burst 6).  
- Buyers returns (`/claims` и `/claim`): 20 req/min (burst 10).

**Примеры запросов и ответов.**

*Есть ли новые вопросы/отзывы:*
```bash
curl -sS -X GET \
  'https://feedbacks-api.wildberries.ru/api/v1/new-feedbacks-questions' \
  -H 'Authorization: <WB_TOKEN>'
```

*Ответ (пример из документации):*
```json
{
  "data": {"hasNewQuestions": true, "hasNewFeedbacks": false},
  "error": false,
  "errorText": "",
  "additionalErrors": null
}
```


*Список отзывов:*
```bash
curl -sS -X GET \
  'https://feedbacks-api.wildberries.ru/api/v1/feedbacks?isAnswered=false&take=50&skip=0&order=dateDesc' \
  -H 'Authorization: <WB_TOKEN>'
```

*Фрагмент ответа (пример из документации):*
```json
{
  "data": {
    "countUnanswered": 52,
    "countArchive": 1000,
    "feedbacks": [
      {
        "id": "YX52RZEBhH9mrcYdEJuD",
        "text": "Спасибо, всё подошло",
        "productValuation": 5,
        "createdDate": "2024-09-26T10:20:48+03:00"
      }
    ]
  },
  "error": false,
  "errorText": "",
  "additionalErrors": null
}
```


*Список заявок на возврат покупателей:*
```bash
curl -sS -X GET \
  'https://returns-api.wildberries.ru/api/v1/claims?is_archive=false&limit=50&offset=0' \
  -H 'Authorization: <WB_TOKEN>'
```

*Фрагмент ответа (пример из документации):*
```json
{
  "claims": [
    {
      "id": "fe3e9337-e9f9-423c-8930-946a8ebef80",
      "claim_type": 1,
      "status": 2,
      "nm_id": 196320101,
      "user_comment": "Длина провода не соответствует описанию",
      "dt": "2025-03-26T17:06:12.245611",
      "dt_update": "2025-05-10T18:01:06.999613",
      "actions": ["autorefund1", "approve1"],
      "price": 157,
      "currency_code": "643"
    }
  ],
  "total": 31
}
```


*Ответ на заявку (PATCH, опционально для агента как “suggested action”):*
```bash
curl -sS -X PATCH \
  'https://returns-api.wildberries.ru/api/v1/claim' \
  -H 'Authorization: <WB_TOKEN>' \
  -H 'Content-Type: application/json' \
  -d '{"id":"fe3e9337-e9f9-423c-8930-946a8ebef80","action":"rejectcustom","comment":"The photo is not related to the product in the application"}'
```
Схема `action/comment` и правила (когда comment обязателен) даны в документации.

**Параметры tool (входы/выходы).**

*Входы*:
- `mode` (`"unseen_flags"|"feedbacks"|"questions"|"claims"`).  
- `pagination` (`take/skip` или `limit/offset`).  
- `filters` (по nmId, период Unix timestamps для feedbacks count и т.п.).  
- `actions_policy` (bool) — если включено, агент может предлагать draft‑решения для возвратов, но не отправлять без подтверждения (это уже продуктовая политика, не ограничение API).

*Выходы*:
```json
{
  "sla": {"unanswered_questions": 1, "unanswered_feedbacks": 52},
  "items": [{"type":"feedback","id":"...","rating":5,"text":"..."}],
  "claims": [{"id":"...","nmId":196320101,"status":2,"actions":["approve1"]}],
  "alerts": [{"type":"reputation_risk","severity":"high","reason":"много неотвеченных отзывов"}]
}
```

**Ошибки и исключения.**
- Типовые ошибки `401/402/403/429` описаны в документации; для Buyers returns и Feedbacks особенно важно соблюдать лимиты.  
- Валидации:  
  - `/feedbacks` требует `isAnswered`, `take`, `skip` как required и накладывает max `take=5000`, `skip<=199990`.  
  - `/claims` требует `is_archive` как required.

---

### Инструмент контроля цен, скидок и ценового карантина

**Цель.** Следить за текущими ценами/скидками продавца, выявлять «плохую оборачиваемость», попадание в ценовой карантин и риск резких ценовых действий, которые могут привести к деградации спроса и/или невозможности изменить цену.

**Ценность для выживаемости.** Ошибки в ценообразовании часто убивают маржу или трафик. Документация прямо объясняет механику **price quarantine**: если новая цена со скидкой минимум в 3 раза меньше старой, товар попадает в карантин и продаётся по старой цене; карантин можно проверять отдельным методом.

**Приоритет внедрения.** P1–P2 (зависит от того, насколько продавец часто меняет цены и участвует в промо).  

**Метрики успеха.**
- Количество SKU в ценовом карантине → 0 или стремится к 0 (как минимум отсутствие неожиданностей).  
- Доля SKU с `isBadTurnover=true` снижается (как прокси улучшения оборачиваемости).  
- Доля дней с отрицательной «промо‑маржой» (расчётно, в связке с тарифами/комиссиями) снижается.

**Эндпоинты WB OpenAPI (Product Management → Prices and Discounts).**
- `GET https://discounts-prices-api.wildberries.ru/api/v2/list/goods/filter` — товары с ценами (пагинация `limit/offset`, фильтр `filterNmID`).  
- `POST https://discounts-prices-api.wildberries.ru/api/v2/list/goods/filter` — получить цены по множеству артикулов (это POST, но он сильно снижает число запросов).  
- `GET https://discounts-prices-api.wildberries.ru/api/v2/list/goods/size/nm` — размеры товара с ценами.  
- `GET https://discounts-prices-api.wildberries.ru/api/v2/quarantine/goods` — товары в ценовом карантине.  

**Лимиты.** Для категории Prices and Discounts: 10 запросов / 6 секунд (interval 600ms, burst 5).

**Требуемые параметры.**
- `/list/goods/filter` (GET): `limit` (≤1000, required), `offset`, `filterNmID` (optional).  
- `/list/goods/size/nm` (GET): `limit` (≤1000, required), `offset`, `nmID` (required).  

**Примеры запросов и ответов.**

*Получить цены (GET):*
```bash
curl -sS -X GET \
  'https://discounts-prices-api.wildberries.ru/api/v2/list/goods/filter?limit=10&offset=0&filterNmID=98486' \
  -H 'Authorization: <WB_TOKEN>'
```

*Ответ (пример из документации):*
```json
{
  "data": {
    "listGoods": [
      {
        "nmID": 98486,
        "vendorCode": "07326060",
        "sizes": [
          {"sizeID": 3123515574, "price": 500, "discountedPrice": 350, "clubDiscountedPrice": 332.5, "techSizeName": "42"}
        ],
        "currencyIsoCode4217": "RUB",
        "discount": 30,
        "clubDiscount": 5,
        "editableSizePrice": true,
        "isBadTurnover": true
      }
    ]
  },
  "error": false,
  "errorText": ""
}
```


*Ценовой карантин:*
```bash
curl -sS -X GET \
  'https://discounts-prices-api.wildberries.ru/api/v2/quarantine/goods' \
  -H 'Authorization: <WB_TOKEN>'
```
Описание логики карантина и то, что для size‑based pricing он не применяется, указано в документации.

**Параметры tool (входы/выходы).**

*Входы*:
- `nm_ids` (optional array) — если пусто, ходим страницами (`limit=1000`, `offset` шагом).  
- `include_sizes` (bool) — тянуть ли `/list/goods/size/nm`.  
- `include_quarantine` (bool).  

*Выходы*:
```json
{
  "prices": [{"nmId": 98486, "price": 500, "discount": 30, "discountedPrice": 350, "isBadTurnover": true}],
  "quarantine": [{"nmId": 123, "reason": "new_price_too_low"}],
  "alerts": [{"type":"price_quarantine","severity":"high","nmId":123}]
}
```

**Ошибки и исключения.**
- `402 Payment required`/`403 Access denied` возможны и должны трактоваться как «нет доступа/нет нужного режима токена/сервисный баланс/ограничение».  
- `429`: агент должен соблюдать 600ms interval (или смотреть `X‑Ratelimit‑Remaining`).

---

### Инструмент риск‑радара: блокировки/скрытия, возвраты продавцу, удержания и комплаенс‑сигналы

**Цель.** Снижать риск «деактивации» продавца и неожиданных потерь денег: мониторить блокировки карточек и скрытия из каталога, отчёт по возвратам продавцу, а также ключевые удержания/штрафы (например self‑purchases deductions и отсутствие маркировки).

**Ценность для выживаемости.** Это прямые «экзистенциальные» угрозы: заблокированные/скрытые карточки = потеря продаж; удержания/штрафы = кассовый разрыв; возвраты продавцу и их статусы/причины = рост затрат и ухудшение метрик.

**Приоритет внедрения.** P0–P1 (минимум блокировки/скрытия — P0 для любого, штрафы — P1/P2 в зависимости от категории).  

**Метрики успеха.**
- Time‑to‑detect blocked/shadowed card: < 1 день, и 0 «неувиденных» блокировок.  
- Снижение суммы удержаний/штрафов (self‑purchase deductions, missing labeling) на X% за квартал.  
- Снижение возвратов продавцу «по причине блокировки товара» (как индикатор комплаенса).

**Эндпоинты WB OpenAPI (Reports).**
- Блокировки/скрытия:
  - `GET https://seller-analytics-api.wildberries.ru/api/v1/analytics/banned-products/blocked`  
  - `GET https://seller-analytics-api.wildberries.ru/api/v1/analytics/banned-products/shadowed`  
- Возвраты продавцу (report до 31 дня):
  - `GET https://seller-analytics-api.wildberries.ru/api/v1/analytics/goods-return?dateFrom=...&dateTo=...`  
- Удержания/штрафы:
  - `GET https://seller-analytics-api.wildberries.ru/api/v1/analytics/antifraud-details` — self‑purchases deductions (генерация по средам, weekly‑данные, историю можно получить с августа 2023).  
  - `GET https://seller-analytics-api.wildberries.ru/api/v1/analytics/goods-labeling?dateFrom=...&dateTo=...` — удержания за отсутствие маркировки (до 31 дня, с марта 2024).  

**Лимиты (важное).**
- `banned-products/*`: 1 запрос/10 секунд (burst 6).  
- `goods-return`: 1 запрос/мин (burst 10).  
- `antifraud-details`: 1 запрос/10 минут (burst 10).  
- `goods-labeling`: 1 запрос/мин (burst 10).

**Требуемые параметры и примеры.**

*Blocked product cards:*
- required query params: `sort` (enum `brand|nmId|title|vendorCode|reason`), `order` (`asc|desc`).  

```bash
curl -sS -X GET \
  'https://seller-analytics-api.wildberries.ru/api/v1/analytics/banned-products/blocked?sort=nmId&order=asc' \
  -H 'Authorization: <WB_TOKEN>'
```

*Ответ (пример из документации):*
```json
{
  "report": [
    {
      "brand": "Тест22",
      "nmId": 82722944,
      "title": "Гуминовые кислоты - биоактивный противовирусный комплекс на",
      "vendorCode": "пкdeир76",
      "reason": "Контактные данные Продавца и ссылки на иные сайты/группы/сообщества на фотографиях Товара"
    }
  ]
}
```


*Goods return report (возвраты продавцу):*
- required: `dateFrom`, `dateTo` (date, максимум 31 день в одном запросе).  

```bash
curl -sS -X GET \
  'https://seller-analytics-api.wildberries.ru/api/v1/analytics/goods-return?dateFrom=2024-08-13&dateTo=2024-08-27' \
  -H 'Authorization: <WB_TOKEN>'
```

*Фрагмент ответа (пример из документации):*
```json
{
  "report": [
    {
      "barcode": "1680063403480",
      "brand": "dub",
      "completedDt": "2025-03-31T11:33:53",
      "nmId": 12862181,
      "orderId": 2034240826,
      "reason": "Цвет",
      "returnType": "Возврат заблокированного товара",
      "status": "В пути в пвз"
    }
  ]
}
```


*Antifraud details (self‑purchases deductions):*
- optional query `date` (dateFrom периода; без параметра — вся история с августа 2023).  

```bash
curl -sS -X GET \
  'https://seller-analytics-api.wildberries.ru/api/v1/analytics/antifraud-details?date=2023-12-01' \
  -H 'Authorization: <WB_TOKEN>'
```

*Ответ (пример из документации):*
```json
{
  "details": [
    {"nmID": 123456789, "sum": 3540, "currency": "RUB", "dateFrom": "2023-08-23", "dateTo": "2023-08-29"}
  ]
}
```


**Параметры tool (входы/выходы).**

*Входы*:
- `risk_domains` (set: `blocked_cards|shadowed_cards|goods_returns|antifraud|labeling`).  
- `date_from/date_to` — где применимо.  
- `sort/order` — для blocked/shadowed.  

*Выходы*:
```json
{
  "risks": [
    {"type":"blocked_card", "nmId":82722944, "reason":"...", "severity":"critical"},
    {"type":"goods_return_spike", "nmId":12862181, "count_7d":12, "severity":"high"},
    {"type":"penalty", "kind":"antifraud", "sum":3540, "period":"2023-08-23/2023-08-29"}
  ],
  "recommended_actions": [
    "убрать запрещённые элементы с фото/описания и запросить разблокировку",
    "проанализировать причины возвратов и контент/качество партии",
    "проверить процессы маркировки"
  ]
}
```

**Ошибки и исключения.**
- `402 Payment required` и `403`: агент должен уметь объяснить продавцу, что часть отчётов может требовать условий доступа/подписок/прав, и дать чёткий список «какой токен/какая категория/какой доступ».  
- Ограничения по частоте очень разные: вызовы antifraud нельзя делать «каждый час», это должен быть редкий cron.

---

### Инструмент расчёта тарифов и экономики доставки/возвратов

**Цель.** Поддерживать юнит‑экономику: подтягивать комиссии по категориям, тарифы хранения/доставки (box/pallet), тарифы возврата продавцу, тарифы приёмки по складам на ближайшие 14 дней — и на этой базе моделировать минимально допустимую цену/скидку и риски затрат.

**Ценность для выживаемости.** Даже при хороших продажах продавец может «не выжить», если комиссия+логистика+хранение+возвраты съедают маржу. Tariffs API предоставляет именно «коэффициенты/тарифы», которые агент может соединить с ценами, продажами и возвратами.

**Приоритет внедрения.** P1 (особенно для крупногабарита/высоких возвратов/больших складских остатков).  

**Метрики успеха.**
- Доля SKU с отрицательной прогнозной маржой снижается (расчётно).  
- Снижение затрат на хранение на литр/единицу (по коэффициентам и остаткам) за период.  
- Снижение затрат на возврат продавцу (где можно управлять через качество/контент/поставки).

**Эндпоинты WB OpenAPI (Tariffs).**
- `GET https://common-api.wildberries.ru/api/v1/tariffs/commission?locale=ru` — комиссия по категориям/моделям продаж.  
- `GET https://common-api.wildberries.ru/api/v1/tariffs/box?date=YYYY-MM-DD` — тарифы доставки/хранения для коробов.  
- `GET https://common-api.wildberries.ru/api/v1/tariffs/pallet?date=YYYY-MM-DD` — тарифы для паллет.  
- `GET https://common-api.wildberries.ru/api/tariffs/v1/acceptance/coefficients?warehouseIDs=...` — тарифы приёмки на 14 дней (важно для планирования поставок).  
- `GET https://common-api.wildberries.ru/api/v1/tariffs/return?date=YYYY-MM-DD` — тарифы возврата продавцу.  

**Лимиты.**
- `commission`: 1 запрос/мин (burst 2).  
- `box/pallet/return`: до 60 запросов/мин (burst 5).  
- `acceptance/coefficients`: 6 запросов/мин (burst 6).  

**Примеры запросов и ответов.**

*Комиссии:*
```bash
curl -sS -X GET \
  'https://common-api.wildberries.ru/api/v1/tariffs/commission?locale=ru' \
  -H 'Authorization: <WB_TOKEN>'
```

*Ответ (пример из документации):*
```json
{
  "report": [
    {
      "parentID": 657,
      "parentName": "Бытовая техника",
      "subjectID": 6461,
      "subjectName": "Оборудование зуботехническое",
      "kgvpMarketplace": 15.5,
      "kgvpSupplier": 12.5,
      "paidStorageKgvp": 15.5
    }
  ]
}
```


*Тарифы коробов на дату:*
```bash
curl -sS -X GET \
  'https://common-api.wildberries.ru/api/v1/tariffs/box?date=2024-02-01' \
  -H 'Authorization: <WB_TOKEN>'
```

*Фрагмент ответа (пример из документации):*
```json
{
  "response": {
    "data": {
      "warehouseList": [
        {"geoName":"Центральный федеральный округ","warehouseName":"Коледино","boxStorageBase":"0,14"}
      ]
    }
  }
}
```


**Параметры tool (входы/выходы).**

*Входы*:
- `date` (YYYY‑MM‑DD) — для box/pallet/return.  
- `warehouse_ids` (array<int>) — для acceptance coefficients.  
- `locale` — для человекочитаемых названий.  

*Выходы*:
```json
{
  "commission": [{"subjectID": 6461, "kgvpMarketplace": 15.5}],
  "storage_delivery": [{"warehouseName": "Коледино", "boxStorageBase": 0.14}],
  "return_tariffs": [{"warehouseName": "Электросталь", "deliveryDumpSupOfficeBase": "129"}],
  "acceptance": [{"warehouseID": 217081, "coefficient": -1, "allowUnload": false}]
}
```

**Ошибки и исключения.**
- `400` — неверный формат даты.  
- `429` — особенно для `commission` (1/min) агент должен кэшировать и не дергать часто.

## Workflow оркестрации и сценарии

Ниже — логика, как агент выбирает tool, оркестрирует API‑вызовы, обрабатывает результаты и взаимодействует с пользователем с учётом лимитов, подписок и качества данных.

```mermaid
flowchart TD
  U[Пользователь/менеджер] -->|задача/вопрос| A[AI-оркестратор]
  A --> P{Определить намерение}
  P -->|онбординг| T1[Tool: Интеграция и онбординг]
  P -->|просадка продаж| T2[Tool: Пульс заказов/продаж]
  P -->|остатки/дефицит| T3[Tool: Остатки и OOS]
  P -->|конверсия| T4[Tool: Воронка карточек]
  P -->|поиск| T5[Tool: Поиск по товарам]
  P -->|реклама| T6[Tool: Продвижение]
  P -->|отзывы/возвраты покупателей| T7[Tool: Voice of Customer]
  P -->|риски/штрафы| T8[Tool: Риск-радар]
  T1 --> D[(Хранилище фактов/feature store)]
  T2 --> D
  T3 --> D
  T4 --> D
  T5 --> D
  T6 --> D
  T7 --> D
  T8 --> D
  D --> R[Скоринг рисков и объяснения]
  R --> G[Генератор рекомендаций + план действий]
  G --> U

  subgraph Control[Контроль исполнения]
    L[Rate limiter + очереди] --> T2
    L --> T3
    L --> T4
    L --> T5
    L --> T6
    L --> T7
    L --> T8
    E[Error handler: 401/403/402/429] --> A
  end
```
Маппинг «ошибка → действие» опирается на таблицу кодов/рекомендаций WB API (401/402/403/429 и т.д.) и механику заголовков `X‑Ratelimit-*`.

### Примеры сценариев

**Сценарий онбординга нового продавца**
1) Агент запускает Tool интеграции: `GET /ping` и `GET /api/v1/seller-info` для проверки, что токен работает и доступы корректны.  
2) Агент читает лимиты/правила ретраев из General и сохраняет конфигурацию rate limiting (token bucket).  
3) Агент включает базовые cron‑потоки: orders/sales (1 req/min каждый), warehouse_remains (например 2–4 раза в день в зависимости от объёма), blocked/shadowed (раз в день), feedbacks/questions unseen (каждые 10–30 минут, если лимиты позволяют).  

**Сценарий обнаружения риска деактивации (блокировка/скрытие)**
1) Агент вызывает `GET banned-products/blocked` и `GET banned-products/shadowed` (с нужной сортировкой).  
2) Если найдено >0 элементов: формирует список nmId + причины; предлагает типовые действия (исправить контент/фото/описание), и ставит «красный риск» на выручку, связывая с падением orders/sales по этим nmId из Statistics.  
3) Дальше агент проверяет `goods-return` на предмет возвратов типа «возврат заблокированного товара» как дополнительный сигнал.  

**Сценарий оптимизации остатков**
1) Агент строит прогноз дней запаса: берёт warehouse_remains (остатки) + sales/orders history (скорость продаж) и выделяет перечень nmId в зоне риска (например < 7 дней).  
2) При наличии рекламы агент добавляет влияние кампаний: если товар активно рекламируется и в дефиците, риск потерь выше → рекомендация «снизить ставки/остановить кампанию или ускорить пополнение».  
3) Если продавец планирует поставку, агент использует `acceptance/coefficients` (тарифы приёмки по складам на 14 дней) чтобы подсказать «куда/когда выгоднее сдавать».  

**Сценарий реагирования на возвраты и репутацию**
1) Агент проверяет флаги `new-feedbacks-questions` и количество неотвеченных (count‑unanswered).  
2) Если неотвеченных много: подтягивает списки feedbacks/questions с пагинацией, группирует по nmId и тематике (например причины негатива), и связывает с падением конверсии воронки.  
3) По возвратам покупателей: тянет `/claims?is_archive=false`, выделяет заявки с частыми причинами и предлагает шаблоны решений (approve/reject), но фактический PATCH держит как «действие с подтверждением», чтобы соответствовать политике «в основном GET».  

**Сценарий контроля рекламы**
1) Агент получает список кампаний (`promotion/count`) и их параметры (`advert/v2/adverts`). 
2) Пакетом до 50 ids забирает `/adv/v3/fullstats` за последние 7–14 дней и считает ROAS/CPA, сопоставляя с продажами по nmId.  
3) Если расход высокий, а выкуп/заказы не растут: агент рекомендует проверить цену/остатки/карточку (инструменты цен и остатков) и/или изменить кампанию.  

## Эксплуатационные требования и сравнение tools

Ниже — сравнительная таблица (частоты и SLA — **целевые** для вашей системы и должны быть подогнаны под фактические лимиты и объём продавца; лимиты по API — из документации).

| Tool | Основные эндпоинты | Рекомендуемая частота вызовов | Критичность | Пример целевого SLA/latency (ваша система) |
|---|---|---:|---|---|
| Интеграция и онбординг | `/ping`, `/api/v1/seller-info`, `/api/communications/v2/news` | при подключении + 1–2 раза/день | Высокая | 2–10s на запрос, общий онбординг < 5 мин |
| Пульс заказов/продаж | `supplier/orders`, `supplier/sales` | `1 req/min` на поток (строго по лимитам), инкремент по `lastChangeDate` | Критическая | 5–20s на запрос + очередь; алерт < 60 мин |
| Остатки и OOS | `warehouse_remains` (task/status/download), `supplier/stocks` | `warehouse_remains`: 2–6 раз/сутки; `stocks`: 1–2 раза/сутки | Критическая | отчёт: 1–5 мин end‑to‑end (с ожиданием ready) |
| Воронка карточек | `sales-funnel/products`, `.../history`| 2–4 раза/сутки или по событию «просадка продаж» | Высокая | 10–60s на пакетный анализ |
| Поиск по товарам | `search-report/*` | 1–2 раза/сутки + ad‑hoc по SKU | Средняя/Высокая | 30–120s на полный разбор, из-за лимитов |
| Продвижение | `promotion/count`, `advert/v2/adverts`, `fullstats`, `balance`, `budget` | `fullstats`: 1–4 раза/сутки; остальные — чаще | Высокая | 10–60s на сбор; алерт «burn rate» < 2 часа |
| Voice of Customer | `new-feedbacks-questions`, `feedbacks`, `questions`, `claims` | каждые 10–30 минут (если объёмы/лимиты позволяют) | Высокая | 5–30s на обновление + приоритизация |
| Риск-радар | `banned-products/*`, `goods-return`, `antifraud-details`, `goods-labeling` | blocked/shadowed — 1 раз/сутки; goods-return — 1 раз/сутки; antifraud — 1 раз/нед | Критическая | алерт < 24h, отчёты по расписанию |

## Безопасность, токены, доступы и мониторинг

### Хранение токенов и модель доступа

1) **Минимальные права**: для аналитического агента по умолчанию выбирать режим Read‑Only, и только отдельным компонентам давать Write (например ответы на возвраты PATCH, если вы это автоматизируете). Механика выбора категорий и уровня доступа токена описана в General → How to create a token.

2) **Сегментация токенов**: использовать отдельные токены под группы методов (Statistics, Analytics, Promotion, Feedbacks/Returns), чтобы при компрометации или ошибках ротации не «ронять всё сразу». Документация подчёркивает, что категория токена должна совпадать с категорией API.

3) **Тип токена и контур**:  
- Personal token WB описывает как «чувствительный» и прямо говорит, что его нельзя передавать третьим лицам и использовать в cloud‑сервисах. Это критично, если вы строите SaaS‑агента.  
- Для партнёрских сервисов WB рекомендует OAuth 2.0 как более безопасный механизм (в FAQ указаны сроки жизни access/refresh).

4) **Секрет‑менеджмент**: хранить токены в KMS/Secrets Manager, выдавать приложению по short‑lived access, логировать доступы, внедрить ротацию (у обычного токена срок 180 дней).

### Логирование и мониторинг

- Логировать: `request_id` (если есть), endpoint, статус, latency, `X‑Ratelimit‑Remaining`, и тексты ошибок (особенно `detail` у `404/429`, WB отмечает что там бывает полезная информация).  
- Мониторить как метрики: доля `401/403/402/429`, средний lag по watermark (`lastChangeDate`), время генерации отчётов (warehouse_remains), и долю «пустых» ответов (например `[]` для догрузки — это нормально, но важно отличать от деградации).  
- Для узких лимитов (1 req/min) обязательно иметь очередь и дедупликацию запросов (иначе агент будет конкурировать сам с собой).

## Оценка трудозатрат и roadmap

Оценки ниже — типовые для команды 1–2 backend + 1 data/analyst + QA/DevOps; точные зависят от архитектуры (SaaS vs on‑prem), объёма продавцов и требований комплаенса.

### Минимум усилий

Смысл: быстрый MVP «ранние алерты и базовые советы».

- Реализовать Tools: Интеграция/онбординг, Пульс заказов/продаж, Остатки (warehouse_remains), Риск-радар (blocked/shadowed).  
- Хранилище: простая БД + watermark (по `lastChangeDate`).  
- UI: 5–10 ключевых алертов + объяснения.

### Средний уровень усилий

Смысл: перейти от алертов к управляемому «плану действий».

- Добавить: Воронку карточек, Продвижение fullstats, Voice of Customer (new flags + списки + claims).  
- Ввести risk scoring: OOS‑риск, падение конверсии, репутационный риск, burn‑rate рекламы.
- Добавить «что‑если» рекомендации на базе тарифов/цен (Tariffs + Prices).

### Максимум усилий

Смысл: полноценный «автопилот аналитики» (безопасный и объяснимый).

- Поиск по товарам (Search report) при наличии Jam + связка с контентными улучшениями и рекламой.  
- ML‑модели: прогноз продаж, оптимизация запасов, выявление причин возвратов по текстам отзывов/заявок.
- Продвинутая безопасность: OAuth‑подключение для SaaS, аудит, RBAC для команды продавца.

## Предположения и открытые вопросы

Ниже — явный список предположений, которые вы не уточнили, и которые влияют на дизайн.

1) **Модель работы**: агент работает как SaaS (обслуживает много продавцов) или on‑prem для одного продавца. Это определит допустимость использования Personal token (WB предупреждает, что personal token нельзя использовать в cloud‑сервисах).

2) **Тип авторизации**: используете обычные токены (180 дней) или OAuth 2.0. В FAQ указано, что обычный токен истекает через 180 дней, а OAuth access token живёт 12 часов и обновляется refresh token‑ом (до 30 дней).

3) **Наличие подписки Jam** у продавца: без неё часть аналитики (например Search Queries for Your Items) недоступна.

4) **Масштаб продавца**: число nmId/SKU, объём заказов/продаж в сутки. Это критично из‑за лимитов 1 req/min для статистики и ограничений по строкам (80k/60k) — потребуется корректный инкремент и собственное хранилище истории.

5) **Частота обновления, которую вы хотите видеть**: «каждые 30 минут» (как у Statistics) или «почти реал‑тайм» (тогда придётся принимать ограничения WB API и строить событийную модель на своём кэше).

6) **Границы ответственности агента**: он только предлагает действия (рекомендации), или автоматически выполняет (что потребует write‑доступов и продуктовых ограничений). WB API позволяет некоторые write‑операции (например PATCH по возвратам покупателей), но вы указали предпочтение GET, поэтому в дизайне это вынесено как опциональное действие с подтверждением.

7) **Определение «успеха»**: какую именно бизнес‑метрику вы хотите оптимизировать для «выживаемости» (например: вероятность активного статуса через 90 дней, LTV продавца, доля продавцов без блокировок, cashflow‑устойчивость). Для каждой цели можно настроить risk scoring по данным API, но KPI нужно закрепить.