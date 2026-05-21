import copy
from datetime import date, datetime, timedelta, timezone
from typing import Any

_REFERENCE_END_DATE = date.today()


def _dt(days_offset: int, time_str: str) -> str:
    """ISO datetime string relative to _REFERENCE_END_DATE with +03:00 timezone."""
    d = _REFERENCE_END_DATE + timedelta(days=days_offset)
    return f"{d.isoformat()}T{time_str}+03:00"


def _event(
    days_offset: int,
    event_type: str,
    event_label: str,
    description: str,
    details: dict[str, Any],
) -> dict[str, Any]:
    return {
        "date": (_REFERENCE_END_DATE + timedelta(days=days_offset)).isoformat(),
        "event_type": event_type,
        "event_label": event_label,
        "description": description,
        "details": details,
    }


_SELLER = {
    "name": "ООО Северный Маркет",
    "sid": "synthetic-seller-001",
    "tin": "1234567890",
    "tradeMark": "North Market",
}

_NEWS = [
    {
        "id": 101,
        "date": _dt(-23, "09:00:00"),
        "header": "Изменение комиссий на спортивную обувь с апреля",
        "content": "С апреля меняются комиссии для части моделей спортивной обуви.",
        "types": [{"id": 2, "name": "Тарифы"}],
    },
    {
        "id": 102,
        "date": _dt(-20, "11:30:00"),
        "header": "Новый слот поставок на складе Коледино",
        "content": "В расписании поставок открылся дополнительный слот для отгрузок в Коледино.",
        "types": [{"id": 3, "name": "Логистика"}],
    },
    {
        "id": 103,
        "date": _dt(-17, "14:15:00"),
        "header": "Обновлены требования к фото для fashion-категорий",
        "content": "Для fashion-категорий обновлены рекомендации по основному фото и ракурсам.",
        "types": [{"id": 5, "name": "Контент"}],
    },
    {
        "id": 104,
        "date": _dt(-14, "10:05:00"),
        "header": "Ускоренная приемка сезонных товаров в Электростали",
        "content": "Сезонные товары на складе Электросталь теперь проходят ускоренную приемку.",
        "types": [{"id": 3, "name": "Логистика"}],
    },
    {
        "id": 105,
        "date": _dt(-11, "16:20:00"),
        "header": "Алгоритм ранжирования усилил влияние конверсии в заказ",
        "content": "В поисковом ранжировании вырос вес метрик конверсии в заказ.",
        "types": [{"id": 41, "name": "Аналитика продавца"}],
    },
    {
        "id": 106,
        "date": _dt(-7, "13:45:00"),
        "header": "Для продавцов открыт новый отчет по поисковым фразам",
        "content": "В кабинете появился дополнительный отчет по поисковым фразам.",
        "types": [{"id": 8, "name": "API"}],
    },
    {
        "id": 107,
        "date": _dt(-3, "12:10:00"),
        "header": "Снижен порог участия в акции выходного дня",
        "content": "Порог входа в акцию выходного дня снижен для ряда категорий.",
        "types": [{"id": 4, "name": "Маркетинг"}],
    },
]

_PRODUCTS: list[dict[str, Any]] = [
    {
        "nm_id": 91000101,
        "title": "Кроссовки мужские городские синие NorthWind",
        "vendor_code": "SNK-001",
        "subject_name": "Кроссовки",
        "brand": "NorthWind",
        "avg_price_rub": 4290,
        "open_card_count": 4100,
        "add_to_cart_count": 780,
        "orders_count": 280,
        "buyouts_count": 248,
        "cancel_count": 18,
        "history_pattern": [0.78, 0.89, 0.95, 1.0, 1.07, 1.12, 1.19],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 62, "inWayToClient": 4, "inWayFromClient": 1},
            {
                "warehouseName": "Электросталь",
                "quantity": 28,
                "inWayToClient": 2,
                "inWayFromClient": 0,
            },
        ],
        "search_terms": [
            {"searchText": "кроссовки мужские", "frequency": 5200, "ordersCount": 118},
            {"searchText": "кроссовки синие мужские", "frequency": 2600, "ordersCount": 74},
            {"searchText": "кроссовки northwind", "frequency": 900, "ordersCount": 28},
            {"searchText": "кроссовки городские", "frequency": 1400, "ordersCount": 33},
        ],
    },
    {
        "nm_id": 91000102,
        "title": "Кроссовки мужские беговые белые NorthWind",
        "vendor_code": "SNK-002",
        "subject_name": "Кроссовки",
        "brand": "NorthWind",
        "avg_price_rub": 4590,
        "open_card_count": 3650,
        "add_to_cart_count": 610,
        "orders_count": 198,
        "buyouts_count": 176,
        "cancel_count": 15,
        "history_pattern": [0.81, 0.9, 0.94, 0.98, 1.0, 1.12, 1.15],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 18, "inWayToClient": 3, "inWayFromClient": 1},
            {"warehouseName": "Казань", "quantity": 6, "inWayToClient": 1, "inWayFromClient": 0},
        ],
        "search_terms": [
            {"searchText": "беговые кроссовки мужские", "frequency": 4300, "ordersCount": 82},
            {"searchText": "кроссовки белые мужские", "frequency": 2900, "ordersCount": 61},
            {"searchText": "кроссовки для бега", "frequency": 2100, "ordersCount": 39},
        ],
    },
    {
        "nm_id": 91000103,
        "title": "Кроссовки женские повседневные бежевые NorthWind",
        "vendor_code": "SNK-003",
        "subject_name": "Кроссовки",
        "brand": "NorthWind",
        "avg_price_rub": 3990,
        "open_card_count": 3180,
        "add_to_cart_count": 520,
        "orders_count": 162,
        "buyouts_count": 147,
        "cancel_count": 9,
        "history_pattern": [0.84, 0.88, 0.93, 0.97, 1.0, 1.08, 1.13],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 24, "inWayToClient": 2, "inWayFromClient": 1},
            {
                "warehouseName": "Электросталь",
                "quantity": 14,
                "inWayToClient": 1,
                "inWayFromClient": 0,
            },
        ],
        "search_terms": [
            {"searchText": "кроссовки женские бежевые", "frequency": 2400, "ordersCount": 49},
            {"searchText": "кроссовки повседневные женские", "frequency": 1600, "ordersCount": 31},
            {"searchText": "кроссовки northwind женские", "frequency": 700, "ordersCount": 18},
        ],
    },
    {
        "nm_id": 91000104,
        "title": "Кеды унисекс высокие графит NorthWind",
        "vendor_code": "SNK-004",
        "subject_name": "Кеды",
        "brand": "NorthWind",
        "avg_price_rub": 3490,
        "open_card_count": 980,
        "add_to_cart_count": 120,
        "orders_count": 28,
        "buyouts_count": 24,
        "cancel_count": 3,
        "history_pattern": [0.73, 0.79, 0.88, 0.95, 1.0, 1.07, 1.14],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 41, "inWayToClient": 0, "inWayFromClient": 1},
        ],
        "search_terms": [
            {"searchText": "кеды высокие унисекс", "frequency": 620, "ordersCount": 12},
            {"searchText": "кеды графит", "frequency": 300, "ordersCount": 6},
        ],
    },
    {
        "nm_id": 91000105,
        "title": "Кроссовки детские легкие lime NorthWind",
        "vendor_code": "SNK-005",
        "subject_name": "Кроссовки",
        "brand": "NorthWind",
        "avg_price_rub": 2890,
        "open_card_count": 1450,
        "add_to_cart_count": 260,
        "orders_count": 74,
        "buyouts_count": 68,
        "cancel_count": 4,
        "history_pattern": [0.8, 0.83, 0.9, 0.96, 1.0, 1.08, 1.11],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 9, "inWayToClient": 1, "inWayFromClient": 0},
            {"warehouseName": "Казань", "quantity": 0, "inWayToClient": 0, "inWayFromClient": 0},
        ],
        "search_terms": [
            {"searchText": "кроссовки детские", "frequency": 2000, "ordersCount": 32},
            {"searchText": "детские кроссовки lime", "frequency": 650, "ordersCount": 10},
        ],
    },
    {
        "nm_id": 91000106,
        "title": "Кроссовки мужские trail черные PeakLine",
        "vendor_code": "SNK-006",
        "subject_name": "Кроссовки",
        "brand": "PeakLine",
        "avg_price_rub": 5190,
        "open_card_count": 2520,
        "add_to_cart_count": 330,
        "orders_count": 88,
        "buyouts_count": 80,
        "cancel_count": 7,
        "history_pattern": [1.18, 1.15, 1.10, 0.43, 0.35, 0.55, 0.70],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 4, "inWayToClient": 2, "inWayFromClient": 0},
            {
                "warehouseName": "Электросталь",
                "quantity": 0,
                "inWayToClient": 0,
                "inWayFromClient": 0,
            },
        ],
        "search_terms": [
            {"searchText": "трейловые кроссовки мужские", "frequency": 1700, "ordersCount": 24},
            {"searchText": "кроссовки trail", "frequency": 760, "ordersCount": 11},
            {"searchText": "кроссовки peakline", "frequency": 540, "ordersCount": 8},
        ],
    },
    {
        "nm_id": 91000201,
        "title": "Футболка базовая белая CottonWay",
        "vendor_code": "TEE-001",
        "subject_name": "Футболки",
        "brand": "CottonWay",
        "avg_price_rub": 1190,
        "open_card_count": 2980,
        "add_to_cart_count": 640,
        "orders_count": 255,
        "buyouts_count": 232,
        "cancel_count": 10,
        "history_pattern": [0.86, 0.89, 0.93, 0.97, 1.0, 1.06, 1.1],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 95, "inWayToClient": 3, "inWayFromClient": 2},
            {
                "warehouseName": "Электросталь",
                "quantity": 44,
                "inWayToClient": 2,
                "inWayFromClient": 1,
            },
        ],
        "search_terms": [
            {"searchText": "футболка белая базовая", "frequency": 3900, "ordersCount": 96},
            {"searchText": "белая футболка хлопок", "frequency": 2100, "ordersCount": 52},
            {"searchText": "футболка cottonway", "frequency": 680, "ordersCount": 17},
        ],
    },
    {
        "nm_id": 91000202,
        "title": "Футболка oversize черная CottonWay",
        "vendor_code": "TEE-002",
        "subject_name": "Футболки",
        "brand": "CottonWay",
        "avg_price_rub": 1490,
        "open_card_count": 2210,
        "add_to_cart_count": 302,
        "orders_count": 84,
        "buyouts_count": 72,
        "cancel_count": 8,
        "history_pattern": [0.77, 0.81, 0.9, 0.96, 1.0, 1.08, 1.16],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 11, "inWayToClient": 1, "inWayFromClient": 0},
        ],
        "search_terms": [
            {"searchText": "футболка oversize черная", "frequency": 1850, "ordersCount": 30},
            {"searchText": "черная футболка oversize", "frequency": 1320, "ordersCount": 21},
        ],
    },
    {
        "nm_id": 91000203,
        "title": "Футболка спортивная dry-fit синяя ActiveLoop",
        "vendor_code": "TEE-003",
        "subject_name": "Футболки",
        "brand": "ActiveLoop",
        "avg_price_rub": 1690,
        "open_card_count": 1120,
        "add_to_cart_count": 146,
        "orders_count": 40,
        "buyouts_count": 36,
        "cancel_count": 3,
        "history_pattern": [0.74, 0.8, 0.89, 0.95, 1.0, 1.07, 1.13],
        "stocks": [
            {
                "warehouseName": "Электросталь",
                "quantity": 7,
                "inWayToClient": 0,
                "inWayFromClient": 0,
            },
            {"warehouseName": "Казань", "quantity": 3, "inWayToClient": 0, "inWayFromClient": 0},
        ],
        "search_terms": [
            {"searchText": "спортивная футболка мужская", "frequency": 980, "ordersCount": 16},
            {"searchText": "dry fit футболка", "frequency": 720, "ordersCount": 11},
        ],
    },
    {
        "nm_id": 91000204,
        "title": "Лонгслив серый меланж CottonWay",
        "vendor_code": "TEE-004",
        "subject_name": "Лонгсливы",
        "brand": "CottonWay",
        "avg_price_rub": 1590,
        "open_card_count": 860,
        "add_to_cart_count": 92,
        "orders_count": 22,
        "buyouts_count": 18,
        "cancel_count": 2,
        "history_pattern": [0.79, 0.82, 0.9, 0.96, 1.0, 1.08, 1.12],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 37, "inWayToClient": 0, "inWayFromClient": 1},
        ],
        "search_terms": [
            {"searchText": "лонгслив серый", "frequency": 510, "ordersCount": 7},
            {"searchText": "лонгслив мужской", "frequency": 680, "ordersCount": 9},
        ],
    },
    {
        "nm_id": 91000205,
        "title": "Поло темно-синее CottonWay",
        "vendor_code": "TEE-005",
        "subject_name": "Поло",
        "brand": "CottonWay",
        "avg_price_rub": 1890,
        "open_card_count": 640,
        "add_to_cart_count": 74,
        "orders_count": 19,
        "buyouts_count": 17,
        "cancel_count": 1,
        "history_pattern": [0.82, 0.84, 0.9, 0.95, 1.0, 1.05, 1.1],
        "stocks": [
            {
                "warehouseName": "Электросталь",
                "quantity": 22,
                "inWayToClient": 0,
                "inWayFromClient": 0,
            },
        ],
        "search_terms": [],
    },
    {
        "nm_id": 91000301,
        "title": "Джинсы прямые темно-синие DenimLab",
        "vendor_code": "DEN-001",
        "subject_name": "Джинсы",
        "brand": "DenimLab",
        "avg_price_rub": 3190,
        "open_card_count": 1880,
        "add_to_cart_count": 214,
        "orders_count": 66,
        "buyouts_count": 58,
        "cancel_count": 5,
        "history_pattern": [0.83, 0.86, 0.92, 0.96, 1.0, 1.07, 1.12],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 33, "inWayToClient": 2, "inWayFromClient": 0},
            {"warehouseName": "Казань", "quantity": 14, "inWayToClient": 0, "inWayFromClient": 0},
        ],
        "search_terms": [
            {"searchText": "джинсы прямые мужские", "frequency": 1200, "ordersCount": 21},
            {"searchText": "джинсы темно синие", "frequency": 860, "ordersCount": 12},
        ],
    },
    {
        "nm_id": 91000302,
        "title": "Джинсы mom fit голубые DenimLab",
        "vendor_code": "DEN-002",
        "subject_name": "Джинсы",
        "brand": "DenimLab",
        "avg_price_rub": 3390,
        "open_card_count": 920,
        "add_to_cart_count": 104,
        "orders_count": 25,
        "buyouts_count": 22,
        "cancel_count": 2,
        "history_pattern": [0.76, 0.82, 0.88, 0.95, 1.0, 1.08, 1.13],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 5, "inWayToClient": 1, "inWayFromClient": 0},
            {
                "warehouseName": "Электросталь",
                "quantity": 2,
                "inWayToClient": 0,
                "inWayFromClient": 0,
            },
        ],
        "search_terms": [
            {"searchText": "джинсы mom fit", "frequency": 740, "ordersCount": 11},
            {"searchText": "голубые джинсы женские", "frequency": 930, "ordersCount": 13},
        ],
    },
    {
        "nm_id": 91000303,
        "title": "Джинсы slim черные DenimLab",
        "vendor_code": "DEN-003",
        "subject_name": "Джинсы",
        "brand": "DenimLab",
        "avg_price_rub": 3090,
        "open_card_count": 540,
        "add_to_cart_count": 52,
        "orders_count": 8,
        "buyouts_count": 7,
        "cancel_count": 1,
        "history_pattern": [1.65, 1.45, 0.95, 0.55, 0.45, 0.35, 0.3],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 28, "inWayToClient": 0, "inWayFromClient": 1},
        ],
        "search_terms": [
            {"searchText": "джинсы slim мужские", "frequency": 390, "ordersCount": 4},
        ],
    },
    {
        "nm_id": 91000304,
        "title": "Шорты джинсовые голубые DenimLab",
        "vendor_code": "DEN-004",
        "subject_name": "Шорты",
        "brand": "DenimLab",
        "avg_price_rub": 2490,
        "open_card_count": 310,
        "add_to_cart_count": 20,
        "orders_count": 3,
        "buyouts_count": 2,
        "cancel_count": 1,
        "history_pattern": [2.4, 2.1, 1.1, 0.55, 0.35, 0.2, 0.2],
        "stocks": [
            {"warehouseName": "Казань", "quantity": 19, "inWayToClient": 0, "inWayFromClient": 0},
        ],
        "search_terms": [],
    },
    {
        "nm_id": 91000401,
        "title": "Рюкзак городской черный UrbanPack",
        "vendor_code": "BAG-001",
        "subject_name": "Рюкзаки",
        "brand": "UrbanPack",
        "avg_price_rub": 2790,
        "open_card_count": 2430,
        "add_to_cart_count": 452,
        "orders_count": 171,
        "buyouts_count": 160,
        "cancel_count": 6,
        "history_pattern": [0.82, 0.87, 0.92, 0.97, 1.0, 1.06, 1.12],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 51, "inWayToClient": 2, "inWayFromClient": 1},
            {
                "warehouseName": "Электросталь",
                "quantity": 23,
                "inWayToClient": 1,
                "inWayFromClient": 0,
            },
        ],
        "search_terms": [
            {"searchText": "рюкзак городской черный", "frequency": 2800, "ordersCount": 63},
            {"searchText": "рюкзак urbanpack", "frequency": 940, "ordersCount": 21},
            {"searchText": "рюкзак для работы", "frequency": 760, "ordersCount": 15},
        ],
    },
    {
        "nm_id": 91000402,
        "title": "Рюкзак школьный серый UrbanPack",
        "vendor_code": "BAG-002",
        "subject_name": "Рюкзаки",
        "brand": "UrbanPack",
        "avg_price_rub": 2390,
        "open_card_count": 1710,
        "add_to_cart_count": 280,
        "orders_count": 94,
        "buyouts_count": 84,
        "cancel_count": 5,
        "history_pattern": [0.79, 0.84, 0.9, 0.96, 1.0, 1.08, 1.14],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 12, "inWayToClient": 1, "inWayFromClient": 0},
            {"warehouseName": "Казань", "quantity": 3, "inWayToClient": 0, "inWayFromClient": 0},
        ],
        "search_terms": [
            {"searchText": "рюкзак школьный серый", "frequency": 1650, "ordersCount": 29},
            {"searchText": "рюкзак в школу", "frequency": 2100, "ordersCount": 34},
        ],
    },
    {
        "nm_id": 91000403,
        "title": "Сумка поясная черная UrbanPack",
        "vendor_code": "BAG-003",
        "subject_name": "Сумки поясные",
        "brand": "UrbanPack",
        "avg_price_rub": 1390,
        "open_card_count": 1180,
        "add_to_cart_count": 146,
        "orders_count": 48,
        "buyouts_count": 44,
        "cancel_count": 2,
        "history_pattern": [0.80, 0.72, 0.58, 0.40, 0.0, 0.0, 0.0],
        "stocks": [
            {
                "warehouseName": "Электросталь",
                "quantity": 0,
                "inWayToClient": 0,
                "inWayFromClient": 0,
            },
            {"warehouseName": "Казань", "quantity": 0, "inWayToClient": 0, "inWayFromClient": 0},
        ],
        "search_terms": [
            {"searchText": "сумка поясная черная", "frequency": 1320, "ordersCount": 18},
            {"searchText": "бананка urbanpack", "frequency": 540, "ordersCount": 7},
        ],
    },
    {
        "nm_id": 91000404,
        "title": "Рюкзак для ноутбука 15 дюймов UrbanPack",
        "vendor_code": "BAG-004",
        "subject_name": "Рюкзаки",
        "brand": "UrbanPack",
        "avg_price_rub": 3690,
        "open_card_count": 420,
        "add_to_cart_count": 36,
        "orders_count": 9,
        "buyouts_count": 8,
        "cancel_count": 1,
        "history_pattern": [1.55, 1.35, 0.95, 0.62, 0.45, 0.36, 0.3],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 6, "inWayToClient": 0, "inWayFromClient": 0},
        ],
        "search_terms": [
            {"searchText": "рюкзак для ноутбука 15", "frequency": 460, "ordersCount": 5},
            {"searchText": "рюкзак для ноутбука", "frequency": 980, "ordersCount": 8},
        ],
    },
    {
        "nm_id": 91000501,
        "title": "Кружка керамическая белая HomeMood",
        "vendor_code": "HOM-001",
        "subject_name": "Кружки",
        "brand": "HomeMood",
        "avg_price_rub": 690,
        "open_card_count": 1540,
        "add_to_cart_count": 290,
        "orders_count": 120,
        "buyouts_count": 111,
        "cancel_count": 4,
        "history_pattern": [0.83, 0.88, 0.93, 0.97, 1.0, 1.07, 1.12],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 78, "inWayToClient": 3, "inWayFromClient": 2},
            {
                "warehouseName": "Электросталь",
                "quantity": 34,
                "inWayToClient": 1,
                "inWayFromClient": 1,
            },
        ],
        "search_terms": [
            {"searchText": "кружка белая керамическая", "frequency": 2200, "ordersCount": 45},
            {"searchText": "кружка home mood", "frequency": 420, "ordersCount": 8},
        ],
    },
    {
        "nm_id": 91000502,
        "title": "Термокружка стальная 450 мл HomeMood",
        "vendor_code": "HOM-002",
        "subject_name": "Термокружки",
        "brand": "HomeMood",
        "avg_price_rub": 1490,
        "open_card_count": 2320,
        "add_to_cart_count": 410,
        "orders_count": 142,
        "buyouts_count": 131,
        "cancel_count": 7,
        "history_pattern": [1.12, 1.08, 1.05, 0.60, 0.08, 0.0, 0.0],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 0, "inWayToClient": 0, "inWayFromClient": 0},
            {"warehouseName": "Казань", "quantity": 0, "inWayToClient": 0, "inWayFromClient": 0},
        ],
        "search_terms": [
            {"searchText": "термокружка 450 мл", "frequency": 2700, "ordersCount": 54},
            {"searchText": "термокружка стальная", "frequency": 1950, "ordersCount": 39},
            {"searchText": "термокружка home mood", "frequency": 360, "ordersCount": 6},
        ],
    },
    {
        "nm_id": 91000503,
        "title": "Набор стаканов стеклянных 6 шт HomeMood",
        "vendor_code": "HOM-003",
        "subject_name": "Стаканы",
        "brand": "HomeMood",
        "avg_price_rub": 1590,
        "open_card_count": 710,
        "add_to_cart_count": 72,
        "orders_count": 18,
        "buyouts_count": 15,
        "cancel_count": 2,
        "history_pattern": [0.76, 0.8, 0.88, 0.95, 1.0, 1.09, 1.15],
        "stocks": [
            {
                "warehouseName": "Электросталь",
                "quantity": 15,
                "inWayToClient": 0,
                "inWayFromClient": 0,
            },
        ],
        "search_terms": [],
    },
    {
        "nm_id": 91000504,
        "title": "Контейнеры для хранения 3 шт HomeMood",
        "vendor_code": "HOM-004",
        "subject_name": "Контейнеры",
        "brand": "HomeMood",
        "avg_price_rub": 990,
        "open_card_count": 1280,
        "add_to_cart_count": 222,
        "orders_count": 92,
        "buyouts_count": 86,
        "cancel_count": 3,
        "history_pattern": [0.82, 0.86, 0.91, 0.96, 1.0, 1.07, 1.11],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 43, "inWayToClient": 2, "inWayFromClient": 0},
            {"warehouseName": "Казань", "quantity": 21, "inWayToClient": 0, "inWayFromClient": 0},
        ],
        "search_terms": [
            {"searchText": "контейнеры для хранения", "frequency": 2100, "ordersCount": 41},
            {"searchText": "контейнеры для еды набор", "frequency": 1320, "ordersCount": 22},
        ],
    },
    {
        "nm_id": 91000505,
        "title": "Плед флисовый серый HomeMood",
        "vendor_code": "HOM-005",
        "subject_name": "Пледы",
        "brand": "HomeMood",
        "avg_price_rub": 1790,
        "open_card_count": 480,
        "add_to_cart_count": 38,
        "orders_count": 6,
        "buyouts_count": 5,
        "cancel_count": 1,
        "history_pattern": [1.9, 1.55, 0.9, 0.45, 0.35, 0.25, 0.2],
        "stocks": [
            {"warehouseName": "Коледино", "quantity": 17, "inWayToClient": 0, "inWayFromClient": 0},
        ],
        "search_terms": [],
    },
]


def _paginate(rows: list[dict[str, Any]], limit: int, offset: int) -> list[dict[str, Any]]:
    start = max(offset, 0)
    end = None if limit <= 0 else start + limit
    return rows[start:end]


def _sum_stock(stock_rows: list[dict[str, int | str]]) -> int:
    return sum(int(row["quantity"]) for row in stock_rows)


def _build_funnel_row(product: dict[str, Any]) -> dict[str, Any]:
    orders_count = product["orders_count"]
    add_to_cart_count = product["add_to_cart_count"]
    open_card_count = product["open_card_count"]
    buyouts_count = product["buyouts_count"]
    cancel_count = product["cancel_count"]
    avg_price_rub = product["avg_price_rub"]
    return {
        "nmId": product["nm_id"],
        "vendorCode": product["vendor_code"],
        "brandName": product["brand"],
        "subjectName": product["subject_name"],
        "openCardCount": open_card_count,
        "addToCartCount": add_to_cart_count,
        "ordersCount": orders_count,
        "ordersSumRub": orders_count * avg_price_rub,
        "buyoutsCount": buyouts_count,
        "buyoutsSumRub": buyouts_count * avg_price_rub,
        "cancelCount": cancel_count,
        "cancelSumRub": cancel_count * avg_price_rub,
        "avgPriceRub": avg_price_rub,
        "avgOrdersCountPerDay": round(orders_count / 7, 2),
        "currentStock": _sum_stock(product["stocks"]),
        "conversions": {
            "addToCartPercent": (
                round(add_to_cart_count / open_card_count * 100, 2) if open_card_count else 0
            ),
            "cartToOrderPercent": (
                round(orders_count / add_to_cart_count * 100, 2) if add_to_cart_count else 0
            ),
            "buyoutsPercent": round(buyouts_count / orders_count * 100, 2) if orders_count else 0,
        },
    }


def _build_history_rows(product: dict[str, Any]) -> list[dict[str, Any]]:
    pattern = product["history_pattern"]
    start_date = _REFERENCE_END_DATE - timedelta(days=len(pattern) - 1)
    rows: list[dict[str, Any]] = []
    for day_index, factor in enumerate(pattern):
        orders = round(product["orders_count"] / len(pattern) * factor)
        add_to_cart = max(orders + 2, round(product["add_to_cart_count"] / len(pattern) * factor))
        open_cards = max(add_to_cart + 5, round(product["open_card_count"] / len(pattern) * factor))
        buyouts = min(orders, round(product["buyouts_count"] / len(pattern) * factor))
        rows.append(
            {
                "dt": (start_date + timedelta(days=day_index)).isoformat(),
                "nmId": product["nm_id"],
                "openCardCount": open_cards,
                "addToCartCount": add_to_cart,
                "ordersCount": orders,
                "ordersSumRub": orders * product["avg_price_rub"],
                "buyoutsCount": buyouts,
            }
        )
    return rows


def _build_search_report_rows(product: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for term in product["search_terms"]:
        rows.append(
            {
                "nmId": product["nm_id"],
                "keyword": term["searchText"],
                "openCardCount": max(term["ordersCount"] * 4, round(term["frequency"] * 0.38)),
                "addToCartCount": max(term["ordersCount"], round(term["ordersCount"] * 1.8)),
                "ordersCount": term["ordersCount"],
            }
        )
    return rows


def _build_search_orders_rows(product: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "searchText": term["searchText"],
            "ordersCount": term["ordersCount"],
            "ordersSumRub": term["ordersCount"] * product["avg_price_rub"],
        }
        for term in product["search_terms"]
    ]


def _build_stock_rows(product: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "nmId": product["nm_id"],
            "warehouseName": row["warehouseName"],
            "quantity": row["quantity"],
            "inWayToClient": row["inWayToClient"],
            "inWayFromClient": row["inWayFromClient"],
        }
        for row in product["stocks"]
    ]


def _build_warehouse_rows(product: dict[str, Any]) -> list[dict[str, str]]:
    return [
        {
            "nmId": str(product["nm_id"]),
            "warehouseName": row["warehouseName"],
            "quantity": str(row["quantity"]),
            "inWayToClient": str(row["inWayToClient"]),
            "inWayFromClient": str(row["inWayFromClient"]),
        }
        for row in product["stocks"]
    ]


_EVENTS_BY_NM: dict[int, list[dict[str, Any]]] = {
    91000101: [
        _event(-18, "seo_update", "Изменение ключевых запросов и тегов",
               "Обновлены ключевые запросы: добавлены 5 новых поисковых фраз",
               {"added": 5, "removed": 2}),
        _event(-12, "photo_change", "Изменение фотографий",
               "Добавлено 3 фото в галерею карточки",
               {"added": 3, "scope": "gallery"}),
        _event(-5, "promotion_join", "Подключение к акции",
               "Карточка включена в акцию «Дни распродаж»",
               {"promotion_name": "Дни распродаж", "discount_pct": 10}),
    ],
    91000102: [
        _event(-22, "price_change", "Изменение цены",
               "Цена снижена с 4890 до 4590 руб.",
               {"old_price": 4890, "new_price": 4590, "delta_pct": -6.1}),
        _event(-10, "description_update", "Обновление описания/характеристик",
               "Обновлено описание и добавлены характеристики материала",
               {}),
    ],
    91000106: [
        _event(-15, "stock_replenishment", "Поставка на склад",
               "Отгружено 45 ед. на склад Коледино",
               {"warehouse": "Коледино", "quantity": 45}),
        _event(-4, "price_change", "Изменение цены",
               "Цена повышена с 4990 до 5490 руб.",
               {"old_price": 4990, "new_price": 5490, "delta_pct": 10.0}),
        _event(-1, "price_change", "Изменение цены",
               "Цена скорректирована с 5490 до 5190 руб.",
               {"old_price": 5490, "new_price": 5190, "delta_pct": -5.5}),
    ],
    91000201: [
        _event(-20, "seo_update", "Изменение ключевых запросов и тегов",
               "Обновлены ключевые запросы, добавлены синонимы для категории",
               {"added": 4, "removed": 1}),
        _event(-9, "promotion_join", "Подключение к акции",
               "Карточка включена в акцию «Белая пятница»",
               {"promotion_name": "Белая пятница", "discount_pct": 15}),
    ],
    91000301: [
        _event(-18, "seo_update", "Изменение ключевых запросов и тегов",
               "Обновлены теги и ключевые фразы для сезонного продвижения",
               {"added": 3, "removed": 0}),
        _event(-6, "promotion_join", "Подключение к акции",
               "Карточка включена в акцию «Джинсовая неделя»",
               {"promotion_name": "Джинсовая неделя", "discount_pct": 8}),
    ],
    91000303: [
        _event(-5, "price_change", "Изменение цены",
               "Цена повышена с 2690 до 3090 руб.; после повышения снизились заказы из корзины",
               {"old_price": 2690, "new_price": 3090, "delta_pct": 14.9}),
        _event(-3, "photo_change", "Изменение фотографий",
               "Главное фото заменено на более тёмное, товар хуже выделяется в выдаче",
               {"changed": 1, "scope": "main_photo"}),
    ],
    91000304: [
        _event(-5, "promotion_end", "Завершение акции",
               "Завершена акция «Джинсовая неделя», скидка 12% снята",
               {"promotion_name": "Джинсовая неделя", "discount_pct": 12}),
        _event(-4, "seo_update", "Изменение ключевых запросов и тегов",
               "Удалены сезонные запросы «шорты женские летние» и «джинсовые шорты»",
               {"added": 0, "removed": 2}),
    ],
    91000401: [
        _event(-16, "description_update", "Обновление описания/характеристик",
               "Обновлено описание, добавлены характеристики материала и объёма",
               {}),
        _event(-8, "photo_change", "Изменение фотографий",
               "Заменено 2 фото в галерее на более качественные",
               {"changed": 2, "scope": "gallery"}),
        _event(-2, "seo_update", "Изменение ключевых запросов и тегов",
               "Обновлены поисковые запросы по результатам анализа",
               {"added": 3, "removed": 2}),
    ],
    91000403: [
        _event(-22, "promotion_end", "Завершение акции",
               "Завершена акция «Летние хиты»",
               {"promotion_name": "Летние хиты"}),
        _event(-5, "stock_out", "Остатки достигли нуля",
               "Остатки исчерпаны: склады Электросталь и Казань обнулились",
               {"warehouses": ["Электросталь", "Казань"], "quantity_before": 0}),
        _event(-2, "price_change", "Изменение цены",
               "Цена снижена с 1590 до 1390 руб. в ожидании поставки",
               {"old_price": 1590, "new_price": 1390, "delta_pct": -12.6}),
    ],
    91000404: [
        _event(-5, "photo_change", "Изменение фотографий",
               "Главное фото заменено: ноутбук на фото не виден, преимущество товара стало неочевидным",
               {"changed": 1, "scope": "main_photo"}),
        _event(-2, "penalty", "Контентный или иной штраф",
               "Получено предупреждение за несоответствие характеристики «диагональ ноутбука» описанию",
               {"penalty_type": "content", "reason": "характеристика не совпадает с описанием"}),
    ],
    91000502: [
        _event(-20, "price_change", "Изменение цены",
               "Цена снижена с 1690 до 1490 руб.",
               {"old_price": 1690, "new_price": 1490, "delta_pct": -11.8}),
        _event(-14, "stock_replenishment", "Поставка на склад",
               "Отгружено 80 ед. на склад Коледино",
               {"warehouse": "Коледино", "quantity": 80}),
        _event(-3, "penalty", "Контентный или иной штраф",
               "Применён контентный штраф: главное фото не соответствует характеристикам",
               {"penalty_type": "content", "reason": "фото не соответствует характеристикам"}),
    ],
    91000505: [
        _event(-5, "price_change", "Изменение цены",
               "Цена повышена с 1490 до 1790 руб. на фоне сезонного снижения спроса",
               {"old_price": 1490, "new_price": 1790, "delta_pct": 20.1}),
        _event(-4, "seo_update", "Изменение ключевых запросов и тегов",
               "Удалены запросы «плед мягкий» и «плед флисовый серый», новых фраз не добавлено",
               {"added": 0, "removed": 2}),
    ],
}

_CARDS = [
    {
        "nm_id": product["nm_id"],
        "title": product["title"],
        "vendor_code": product["vendor_code"],
        "subject_name": product["subject_name"],
        "brand": product["brand"],
    }
    for product in _PRODUCTS
]
_FUNNEL_PRODUCTS = [_build_funnel_row(product) for product in _PRODUCTS]
_FUNNEL_HISTORY = [row for product in _PRODUCTS for row in _build_history_rows(product)]
_SEARCH_REPORT = [row for product in _PRODUCTS for row in _build_search_report_rows(product)]
_SEARCH_TEXTS_BY_NM = {
    product["nm_id"]: [
        {
            "searchText": term["searchText"],
            "frequency": term["frequency"],
            "ordersCount": term["ordersCount"],
        }
        for term in product["search_terms"]
    ]
    for product in _PRODUCTS
}
_SEARCH_ORDERS_BY_NM = {
    product["nm_id"]: _build_search_orders_rows(product) for product in _PRODUCTS
}
_STOCKS = [row for product in _PRODUCTS for row in _build_stock_rows(product)]
_WAREHOUSE_ROWS = [row for product in _PRODUCTS for row in _build_warehouse_rows(product)]


class SyntheticDataset:
    @classmethod
    def seller_news(cls, from_date: str) -> dict[str, Any]:
        checked_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        start_date = date.fromisoformat(from_date)
        return {
            "connectivity": {"ok": True, "checked_at": checked_at},
            "seller": copy.deepcopy(_SELLER),
            "news": {
                "data": [
                    item
                    for item in copy.deepcopy(_NEWS)
                    if date.fromisoformat(item["date"][:10]) >= start_date
                ]
            },
            "limits": {},
            "errors": [],
            "capabilities": {"seller_news": True},
        }

    @classmethod
    def cards(cls) -> list[dict[str, Any]]:
        return copy.deepcopy(_CARDS)

    @classmethod
    def funnel_products(
        cls,
        nm_ids: list[int] | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict[str, Any]:
        rows = copy.deepcopy(_FUNNEL_PRODUCTS)
        if nm_ids:
            rows = [row for row in rows if row["nmId"] in set(nm_ids)]
        total = len(rows)
        return {"data": _paginate(rows, limit, offset), "total": total, "cursor": None}

    @classmethod
    def funnel_history(cls, nm_ids: list[int] | None = None) -> dict[str, Any]:
        rows = copy.deepcopy(_FUNNEL_HISTORY)
        if nm_ids:
            rows = [row for row in rows if row["nmId"] in set(nm_ids)]
        return {"data": rows}

    @classmethod
    def search_report(
        cls,
        nm_ids: list[int] | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict[str, Any]:
        rows = copy.deepcopy(_SEARCH_REPORT)
        if nm_ids:
            rows = [row for row in rows if row["nmId"] in set(nm_ids)]
        rows.sort(key=lambda row: (row["ordersCount"], row["openCardCount"]), reverse=True)
        total = len(rows)
        return {"data": _paginate(rows, limit, offset), "total": total}

    @classmethod
    def search_texts(cls, nm_id: int, limit: int = 20, offset: int = 0) -> dict[str, Any]:
        rows = copy.deepcopy(_SEARCH_TEXTS_BY_NM.get(nm_id, []))
        rows.sort(key=lambda row: (row["ordersCount"], row["frequency"]), reverse=True)
        return {"data": _paginate(rows, limit, offset)}

    @classmethod
    def search_orders(
        cls,
        nm_id: int,
        search_texts: list[str],
        limit: int = 20,
        offset: int = 0,
    ) -> dict[str, Any]:
        search_text_set = {text.strip().lower() for text in search_texts}
        rows = [
            row
            for row in copy.deepcopy(_SEARCH_ORDERS_BY_NM.get(nm_id, []))
            if row["searchText"].strip().lower() in search_text_set
        ]
        rows.sort(key=lambda row: (row["ordersCount"], row["ordersSumRub"]), reverse=True)
        return {"data": _paginate(rows, limit, offset)}

    @classmethod
    def stocks(
        cls,
        nm_ids: list[int] | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict[str, Any]:
        rows = copy.deepcopy(_STOCKS)
        if nm_ids:
            rows = [row for row in rows if row["nmId"] in set(nm_ids)]
        total = len(rows)
        return {"data": _paginate(rows, limit, offset), "total": total}

    @classmethod
    def warehouse_rows(cls) -> list[dict[str, str]]:
        return copy.deepcopy(_WAREHOUSE_ROWS)

    @classmethod
    def product_events_calendar(
        cls,
        nm_id: int,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, Any]:
        today = _REFERENCE_END_DATE
        start = date.fromisoformat(start_date) if start_date else today - timedelta(days=30)
        end = date.fromisoformat(end_date) if end_date else today

        events = copy.deepcopy(_EVENTS_BY_NM.get(nm_id, []))
        events = [
            e for e in events
            if start <= date.fromisoformat(e["date"]) <= end
        ]
        events.sort(key=lambda e: e["date"])

        return {
            "nm_id": nm_id,
            "period": {"start": start.isoformat(), "end": end.isoformat()},
            "events": events,
            "total_events": len(events),
        }

    @classmethod
    def catalog_size(cls) -> int:
        return len(_CARDS)

    @classmethod
    def news_count(cls) -> int:
        return len(_NEWS)
