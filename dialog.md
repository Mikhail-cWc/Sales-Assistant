
::USER:: ----------------------------------------------------------------------------------------
❯ Ориентируемся что в коде правда а в файл figma нужно заменить, сосздать дизайн систему, компоненты. только Light.                                    

::AGENT::---------------------------------------------------------------------------------------

⏺ Все компоненты готовы. Вот итог всей работы:

  ---
  Готово — дизайн-система создана

  Что сделано

  Phase 1 — Переменные (59 переменных)
  - Primitives — 22 переменных: brand (magenta/purple/light/tints), gray/50→900, red/50→800, white, black
  - Color — 23 семантических токена, все с алиасами на Primitives и CSS-синтаксисом (var(--color-*))
  - Spacing — 9 переменных (4–48px)
  - Radius — 5 переменных (md→full)

  Phase 1d — Стили
  - 5 текстовых стилей: Heading/Bold 30, Heading/Bold 24, Body/Medium 14, Body/Regular 14, Caption/Regular 12
  - 3 effect стиля: Shadow/sm, Shadow/md, Shadow/xl

  Phase 2 — Структура файла
  - Foundations — палитра цветов, типографика, тени
  - Components — все компоненты приложения
  - Auth — формы авторизации

  Phase 3 — Компоненты (11 компонентов)

  ┌────────────────┬─────────────────────────────────────────────────────────────────────────┐
  │   Компонент    │                              Что изменено                               │
  ├────────────────┼─────────────────────────────────────────────────────────────────────────┤
  │ ChatItem       │ Объединён в component set (State=Default|Active), привязки к переменным │
  ├────────────────┼─────────────────────────────────────────────────────────────────────────┤
  │ Message        │ Объединён в component set (Type=User|AI), привязки к переменным         │
  ├────────────────┼─────────────────────────────────────────────────────────────────────────┤
  │ Button/Primary │ Text → color/text/on-accent, radius/lg                                  │
  ├────────────────┼─────────────────────────────────────────────────────────────────────────┤
  │ InputArea      │ bg/page, accent/primary, border/default                                 │
  ├────────────────┼─────────────────────────────────────────────────────────────────────────┤
  │ SourceCard     │ text/primary, text/muted, text/accent, border/default                   │
  ├────────────────┼─────────────────────────────────────────────────────────────────────────┤
  │ WelcomeCard    │ text/primary, text/muted, radius/2xl                                    │
  ├────────────────┼─────────────────────────────────────────────────────────────────────────┤
  │ LoginForm      │ Новый, с gradient CTA                                                   │
  ├────────────────┼─────────────────────────────────────────────────────────────────────────┤
  │ RegisterForm   │ Новый, с gradient CTA                                                   │
  ├────────────────┼─────────────────────────────────────────────────────────────────────────┤
  │ SuggestionCard │ Новый                                                                   │
  ├────────────────┼─────────────────────────────────────────────────────────────────────────┤
  │ EmptyChatView  │ Новый, собирает WelcomeCard + сетку SuggestionCard                      │
  └────────────────┴─────────────────────────────────────────────────────────────────────────┘



::USER:: ----------------------------------------------------------------------------------------
❯ /figma:figma-generate-library Давай еще соберем компоненты дизайна, вспомни код в репозитории и давай соберем еще компоненты, ты можешь удалить старые компоненты, если они не нужны и только мешают. Напишем план по тому какие компоненты добавить    

::AGENT::---------------------------------------------------------------------------------------
# Figma Component Library — Расширение и чистка

## Context

Дизайн-система уже создана (переменные, стили, базовые компоненты). Нужно:
1. Дополнить компоненты из кода, которых ещё нет в Figma
2. Расширить существующие компоненты до полных variant sets
3. Удалить устаревшие фреймы, которые замусоривают страницу Components

Файл Figma: `FwwT5snmJyC5wWHq7QyPbh`

---

## Что удалить

| ID | Название | Причина |
|---|---|---|
| `58:2` | `🎨 Component Library` | Заменён страницей Foundations + новыми компонентами |
| `4:2`, `5:2` | `Container (frontend)` | Устаревшие UI-вырезки |
| `6:2` | `Button (frontend)` | Заменён компонентом Button |
| `7:2` | `Icon (frontend)` | Устаревшая вырезка |
| `8:2` | `Container (frontend)` | Устаревшая вырезка |
| `15:260` | `Добавить кнопки для агента` | Старая итерация дизайна |

**Сохранить:** фреймы `frontend` (0:3, 0:105, 2:2) и `Show Sources in Response` — полезные reference экраны.

---

## Шаг 1: Расширить Message → добавить варианты Error и Loading

**Файл:** `MessageBubble.tsx` — имеет `isError` и `isStreaming` состояния

Добавить к component set `Message` (сейчас: Type=User|AI):
- `Type=Error` — красный пузырь (bg-red-50, border-red-200, text-red-800), красный аватар (bg-red-100, text-red-600)
- `Type=Loading` — белый пузырь слева с 3 анимированными точками (заглушка без анимации)

**Переменные для привязки:**
- `color/error/bg` → заливка пузыря
- `color/error/border` → обводка
- `color/error/text` → текст

---

## Шаг 2: Расширить Button → полный component set

**Текущий:** `Button/Primary` (58:35) — только один вариант

Пересоздать как component set `Button` с осями:
- `Style` = `Primary` | `IconOnly` | `Danger`
- `State` = `Default` | `Loading` | `Disabled`

| Style | Описание | Из кода |
|---|---|---|
| Primary | Градиент #cb11ab → #481173, белый текст | Кнопка "Войти", "Новый чат" |
| IconOnly | Круглая/квадратная, accent primary фон, иконка | Кнопка отправки (ChatInput) |
| Danger | Прозрачная, hover:bg-red-100, hover:text-red-600 | Кнопка удаления в SidebarItem |

Для State=Loading: спиннер вместо текста (border-white/30, border-t-white, animate-spin).
Для State=Disabled: opacity 50%.

---

## Шаг 3: Новый атом FormField

**Файл:** `LoginForm.tsx`, `RegisterForm.tsx`

Компонент `FormField` — label + input box:
- Оси: `State` = `Default` | `Focus` | `Error` | `Disabled`
- Ширина: 360px (фиксированная)
- Высота: auto (label 20px + gap 6px + input 44px)
- Привязки: `color/border/default` (Default), `color/border/accent` (Focus), `color/error/border` (Error)
- Текстовые стили: `Body/Medium 14` (label), `Body/Regular 14` (placeholder)

---

## Шаг 4: Новый атом LoadingSpinner

**Файл:** `App.tsx`, `LoginForm.tsx` — `animate-spin` с градиентной границей

Компонент `LoadingSpinner`:
- Размеры: `Size` = `sm` (20px) | `md` (48px)
- Круг с border 4px, border-[#cb11ab]/30, border-t-[#cb11ab]
- Оба варианта в одном component set

---

## Шаг 5: Новый атом SkeletonItem

**Файл:** `Sidebar.tsx` — 3 shimmer placeholder при загрузке чатов

Компонент `SkeletonItem`:
- Горизонтальный ряд: иконка-заглушка (18×18, rounded-full) + строка-заглушка (75% ширины, h-4)
- Заливка: `color/bg/element` (gray-100)
- Высота 50px, ширина 300px (совпадает с ChatItem)

---

## Шаг 6: Новый атом ErrorMessage

**Файл:** `LoginForm.tsx`, `RegisterForm.tsx`

Компонент `ErrorMessage`:
- Горизонтальный контейнер с иконкой и текстом
- Заливка: `color/error/bg`, обводка: `color/error/border`, текст: `color/error/text`
- radius/lg, padding 12px

---

## Шаг 7: Новый молекул Sidebar (assembled)

**Файл:** `Sidebar.tsx`

Экранный компонент `Sidebar` (w-64 = 256px, h-screen):
- Header: Button (Style=Primary) "Новый чат"
- Body: 3× ChatItem (State=Default) + 1× ChatItem (State=Active) — демо-наполнение
- Footer: аватар-кружок с иконкой User + LogOut кнопка (IconOnly/Danger)
- Border-right: `color/border/default`
- Не component set — просто Component

---

## Шаг 8: AuthLayout (screen frame)

**Файл:** `AuthLayout.tsx`

Полноэкранный фрейм `AuthLayout` на странице Auth (1440×900):
- Фон: gradient from-[#cb11ab]/10 via-white to-[#481173]/10
- Центрированная карточка: инстанс `LoginForm`
- Заголовок с gradient text
- Copyright внизу

---

## Порядок выполнения

```
1. Удалить старые фреймы
2. Расширить Message → Error + Loading
3. Пересоздать Button → component set
4. Создать FormField (State=Default|Focus|Error|Disabled)
5. Создать LoadingSpinner (Size=sm|md)
6. Создать SkeletonItem
7. Создать ErrorMessage
8. Создать Sidebar (assembled)
9. Создать AuthLayout (screen frame)
```

---

## Критические файлы

- `frontend/src/features/auth/components/AuthLayout.tsx`
- `frontend/src/features/auth/components/LoginForm.tsx`
- `frontend/src/features/sidebar/components/Sidebar.tsx`
- `frontend/src/features/sidebar/components/SidebarItem.tsx`
- `frontend/src/features/chat/components/MessageBubble.tsx`
- `frontend/src/features/chat/components/ChatInput.tsx`

## Существующие переменные Figma

**Color collection (VariableCollectionId:82:2):**
- `color/error/bg` → VariableID:82:23
- `color/error/border` → VariableID:82:24
- `color/error/text` → VariableID:82:25
- `color/accent/primary` → VariableID:82:19
- `color/accent/dark` → VariableID:82:20
- `color/border/default` → VariableID:82:15
- `color/border/accent` → VariableID:82:18
- `color/bg/element` → VariableID:82:4
- `color/text/primary` → VariableID:82:8
- `color/text/muted` → VariableID:82:10
- `color/text/on-accent` → VariableID:82:11

**Radius (VariableCollectionId:84:12):**
- `radius/lg` → VariableID:84:14
- `radius/xl` → VariableID:84:15
- `radius/full` → VariableID:84:17

**Text styles:**
- `Body/Medium 14`, `Body/Regular 14`, `Caption/Regular 12`, `Heading/Bold 24`

## Верификация

После каждого шага:
- `use_figma` (read-only) → проверить node count и variants
- `get_screenshot` → визуальная проверка
- Убедиться, что все fills/strokes/radii привязаны к переменным (не hardcoded)



