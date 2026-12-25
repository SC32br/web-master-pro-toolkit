---
name: html-css-modern
description: Use when writing or reviewing HTML and CSS for a site: semantic markup, WCAG 2.2 accessibility, and modern CSS (container queries, :has, nesting, @layer, @scope, @property, view transitions, scroll-driven animations, anchor positioning, popover, @starting-style) with Baseline status, snippets and fallbacks.
---
# HTML и CSS 2024–2026: семантика, доступность, новые возможности

Срез: 30.11.2026. Статусы Baseline взяты из пакета **web-features 3.48.0** (официальные данные WebDX, на которых строятся значки Baseline на MDN и caniuse) — `npm pack web-features`, файл `data.json`. Перед использованием фичи перепроверяй: https://web-platform-dx.github.io/web-features-explorer/ или https://webstatus.dev/.

Обозначения:
- **Baseline high** («широко доступно») — во всех основных браузерах ≥ 30 месяцев. Использовать без оглядки.
- **Baseline low** («недавно доступно») — во всех основных браузерах, но меньше 30 мес. Использовать; для старых iOS/Android — фолбэк или прогрессивное улучшение.
- **Limited** — не во всех движках. Только прогрессивное улучшение через `@supports`.

---

## 1. Семантика HTML (база, без которой всё остальное бессмысленно)

```html
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1"><!-- без user-scalable=no -->
  <title>Диван «Кронос» — купить от производителя в Городе | Пример Мебель</title>
  <meta name="description" content="…">
  <link rel="canonical" href="https://example.ru/catalog/kronos/">
  <meta name="color-scheme" content="light dark">
</head>
<body>
  <a class="skip" href="#main">К содержимому</a>
  <header>
    <nav aria-label="Главное меню">…</nav>
  </header>
  <main id="main">
    <nav aria-label="Хлебные крошки"><ol>…</ol></nav>
    <article>
      <h1>Диван «Кронос»</h1>
      <section aria-labelledby="specs"><h2 id="specs">Характеристики</h2>…</section>
    </article>
  </main>
  <footer>…</footer>
</body>
</html>
```

Правила:
- Один `<h1>`, иерархия заголовков без пропусков. Заголовки — для структуры, не для размера шрифта.
- Ландмарки: `header`, `nav` (с `aria-label`, если их несколько), `main` (один), `aside`, `footer`, `<search>` (Baseline high с 13.04.2026) для формы поиска.
- Кнопка делает действие → `<button>`; ссылка ведёт на адрес → `<a href>`. Никаких `div onclick`.
- Списки — `ul/ol`, таблицы с данными — `table` + `th scope`, не сетка из div.
- Картинки: `alt` по смыслу (декоративные — `alt=""`), `width`/`height` всегда (против CLS).
- Формы: видимый `<label for>`, `autocomplete` (`name`, `tel`, `email`, `street-address`), `inputmode`, ошибки через `aria-describedby`, `:user-invalid` (Baseline high) вместо `:invalid`, чтобы не ругаться до ввода.
- `lang="ru"` и `lang="en"` на иноязычных фрагментах (экранные дикторы и переносы).
- Важный текст, цены, характеристики, schema.org — в исходном HTML (поисковые и ИИ-боты, см. perf-seo-geo-dev).

### Нативные интерактивные элементы (меньше JS — лучше INP и доступность)
| Элемент | Статус | Заметка |
|---|---|---|
| `<dialog>` + `showModal()` | Baseline high | фокус-ловушка и `Esc` бесплатно; `::backdrop` |
| `dialog.requestClose()` | Baseline low (27.05.2025) | закрытие с событием `cancel` |
| `<dialog closedby="any">` | Limited (Chrome 134, Firefox 141) | закрытие кликом мимо; фолбэк — свой обработчик |
| Popover API (`popover`, `popovertarget`) | Baseline low (27.01.2025) | меню, тултипы, тосты без JS; top layer |
| `popover="hint"` | Limited (Chrome 151, Firefox 153) | — |
| Invoker commands (`command`, `commandfor`) | **Baseline low с 12.12.2025** | `<button commandfor="dlg" command="show-modal">` — модалка без единой строки JS |
| Interest invokers (`interestfor`) | Limited (Chrome 149) | тултипы по наведению/фокусу |
| `<details name="faq">` (эксклюзивный аккордеон) | Baseline low (03.09.2024) | FAQ без JS |
| `::details-content` | Baseline low (16.09.2025) | анимация раскрытия |
| `hidden="until-found"` | Limited (Chrome, Firefox 148) | текст находится поиском по странице |
| Customizable `<select>` (`appearance: base-select`) | Limited (Chrome 135, Safari 27) | стилизуемый select; фолбэк — обычный |
| `inert` | Baseline high | блокировать фон под своим оверлеем |

```html
<button commandfor="callback" command="show-modal">Заказать звонок</button>
<dialog id="callback" closedby="any" aria-labelledby="cb-title">
  <h2 id="cb-title">Перезвоним за 15 минут</h2>
  <form method="dialog">…<button>Отправить</button></form>
  <button commandfor="callback" command="close" aria-label="Закрыть">×</button>
</dialog>
```
Фолбэк для старых браузеров: маленький полифил `invokers-polyfill` или `onclick="callback.showModal()"`.

---

## 2. Доступность: WCAG 2.2 (обязательный уровень AA)

- WCAG 2.2 — рекомендация W3C от 05.10.2023; **с 2025 года это ISO/IEC 40500:2025** (https://www.w3.org/press-releases/2025/wcag22-iso-pas/). WCAG 3.0 — только рабочий черновик (последний 10.09.2026), не применять как норму (https://www.w3.org/TR/wcag-3.0/).
- В ЕС с 28.06.2025 действует European Accessibility Act — важно для сайтов, продающих в ЕС. В РФ ориентир — ГОСТ Р 52872-2019 (по сути WCAG 2.1) [Ф/П].

Новые критерии 2.2 (то, что чаще всего ломают):
| Критерий | Что значит на практике |
|---|---|
| 2.4.11 Focus Not Obscured (AA) | Фокус не прячется под липкой шапкой/cookie-баннером → `scroll-padding-top: var(--header-h)` |
| 2.5.7 Dragging Movements (AA) | Любой drag (слайдер, карта, «до/после») дублируется кнопками |
| 2.5.8 Target Size Minimum (AA) | Цели ≥ 24×24 CSS px (мы ставим 44×44 по premium-web-design) |
| 3.2.6 Consistent Help (A) | Контакты/чат в одном месте на всех страницах |
| 3.3.7 Redundant Entry (A) | Не просить ввести то же дважды (адрес доставки = адрес оплаты) |
| 3.3.8 Accessible Authentication (AA) | Без капчи-головоломки как единственного пути; разрешать вставку пароля и менеджеры паролей |
| 4.1.1 Parsing | Удалён из 2.2 |

Базовые проверки:
- Контраст текста ≥ 4.5:1, крупного (≥ 24px или 18.66px bold) ≥ 3:1, иконок и границ полей ≥ 3:1.
- `:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }` — никогда `outline: none` без замены.
- Масштаб 200% и ширина 320px без горизонтального скролла (1.4.10 Reflow).
- `prefers-reduced-motion` (Baseline high) — уважать везде (см. wow-effects).
- Автоматика: axe-core в Playwright (`@axe-core/playwright`), Lighthouse Accessibility; ручная — клавиатура (Tab/Shift+Tab/Esc/Enter/пробел) и NVDA/VoiceOver на ключевом сценарии.

```js
// Playwright + axe
import AxeBuilder from '@axe-core/playwright';
const r = await new AxeBuilder({ page }).withTags(['wcag2a','wcag2aa','wcag21aa','wcag22aa']).analyze();
expect(r.violations).toEqual([]);
```

---

## 3. Современный CSS: карта статусов (30.11.2026)

### 3.1 Архитектура и каскад
| Фича | Статус | Дата Baseline |
|---|---|---|
| Cascade layers `@layer` | high | 14.03.2022 |
| Nesting | high (с 11.06.2026) | low 11.12.2023 |
| `@scope` | **low с 24.03.2026** (Chrome 143, Firefox 146, Safari 26.4) | — |
| Registered custom properties `@property` | low (09.07.2024) | — |
| `@function` (свои CSS-функции) | Limited (Chrome 139) | — |
| `if()` | Limited (Chrome 137) | — |
| `attr()` с типами | Limited (Chrome 133, Firefox 155) | — |

```css
@layer reset, tokens, base, components, utilities;

@layer tokens {
  :root {
    color-scheme: light dark;
    --bg: light-dark(oklch(98% 0.01 85), oklch(18% 0.01 85));
    --ink: light-dark(oklch(22% 0.02 85), oklch(94% 0.01 85));
    --accent: oklch(62% 0.17 35);
    --accent-hover: oklch(from var(--accent) calc(l - 0.08) c h); /* relative color */
  }
}

@layer components {
  .card {
    background: color-mix(in oklch, var(--bg), var(--ink) 4%);
    &:hover { background: color-mix(in oklch, var(--bg), var(--ink) 8%); }
    & .title { font-weight: 600; }
  }
}

/* @scope: стили компонента не протекают во вложенный контент (Baseline low) */
@scope (.product-card) to (.product-card__slot) {
  img { border-radius: 4px; }
}

/* @property: типизированная переменная — её можно анимировать */
@property --angle { syntax: '<angle>'; initial-value: 0deg; inherits: false; }
.ring { background: conic-gradient(from var(--angle), var(--accent), transparent 40%);
        animation: spin 3s linear infinite; }
@keyframes spin { to { --angle: 360deg; } }
```
Фолбэк `@scope` для старых Safari < 26.4: оставить классическую БЭМ-специфичность (стиль внутри `.product-card img`), `@scope` — как дополнительное ограничение.

### 3.2 Цвет
| Фича | Статус |
|---|---|
| OKLCH/Oklab | high (с 09.11.2025) |
| `color-mix()` | high (с 09.11.2025) |
| `light-dark()` | **high с 13.11.2026** |
| Relative colors `oklch(from …)` | low (16.09.2024) |
| `contrast-color()` | в Interop 2026, Limited |
Правило: токены в OKLCH, тёмная тема через `light-dark()` + `color-scheme`, состояния через relative color.

### 3.3 Раскладка и адаптивность
| Фича | Статус |
|---|---|
| Container size queries `@container` | high (14.08.2025) |
| Container **style** queries `@container style(--x: y)` | **low с 19.05.2026** (Firefox 151) |
| Container scroll-state queries | Limited (Chrome 144) |
| Subgrid | high (15.03.2026) |
| `:has()` | high (19.06.2026) |
| `:nth-child(… of S)` | high |
| Media range syntax `(width >= 48rem)` | high |
| `field-sizing: content` | **low с 16.06.2026** — textarea растёт по содержимому |
| `sibling-index()`, `sibling-count()` | **low с 18.08.2026** — каскадные задержки без JS |
| `scrollbar-gutter: stable` | low (11.12.2024) |
| `content-visibility: auto` | low (15.09.2025) |
| `overflow-anchor` | low (14.09.2026) |
| Gap decorations (линии между ячейками) | Limited (Chrome 149) |
| `corner-shape` (squircle) | Limited (Chrome 139) |
| `shape()` | low (24.02.2026) |
| Единицы `lh`, `rlh`, `cqi`, `svh/dvh/lvh` | high; `rcap` low (13.01.2026) |

```css
/* Карточка сама решает раскладку по ширине контейнера */
.cards { container-type: inline-size; container-name: cards; }
@container cards (inline-size >= 40rem) {
  .card { display: grid; grid-template-columns: 1fr 2fr; }
}

/* Style query: вариант темы через переменную */
@container style(--tone: dark) { .card { --ink: white; } }

/* :has — форма подсвечивает себя, если есть ошибка */
form:has(:user-invalid) .submit { opacity: .6; }
/* :has — нет картинки → другая сетка */
.card:not(:has(img)) { grid-template-columns: 1fr; }

/* Каскадная задержка без JS (Baseline low с 18.08.2026) */
.reveal > * { transition-delay: calc(sibling-index() * 60ms); }

/* Длинные списки: браузер не рендерит то, что вне экрана */
.catalog-section { content-visibility: auto; contain-intrinsic-size: auto 800px; }

textarea { field-sizing: content; min-block-size: 3lh; max-block-size: 12lh; }
```
Фолбэк `sibling-index()`: `style="--i: 3"` на элементах и `calc(var(--i) * 60ms)`.

### 3.4 Типографика
| Фича | Статус |
|---|---|
| `text-wrap: balance` | **high с 13.11.2026** |
| `text-wrap: pretty` | Limited (Chrome 117, Safari 26; Firefox — нет) — безопасно, просто игнорируется |
| `font-size-adjust` | low (25.07.2024) — меньше скачка при подмене шрифта |
| `text-box: trim-both cap alphabetic` | Limited (Chrome 133, Safari 18.2) |
| `text-autospace` | Limited |
| `initial-letter` | Limited |
| Variable fonts, `font-variation-settings` | high |

```css
h1, h2 { text-wrap: balance; max-inline-size: 22ch; }
p { text-wrap: pretty; max-inline-size: 65ch; }
body { font-size-adjust: from-font; } /* меньше CLS при swap */
```

### 3.5 Анимация и переходы
| Фича | Статус |
|---|---|
| `@starting-style` | low (06.08.2024) |
| `transition-behavior: allow-discrete` | low (06.08.2024) |
| `interpolate-size: allow-keywords` / `calc-size()` | Limited (Chrome 129) |
| View Transitions (same-document) | **low с 14.10.2025** (Firefox 144) |
| `view-transition-class` | low (14.10.2025) |
| `:active-view-transition` | low (13.01.2026) |
| Cross-document View Transitions | Limited: Chrome 126, Safari 18.2; **Firefox 162 включает 08.12.2026** |
| Element-scoped view transitions | Limited (Chrome 147) |
| Scroll-driven animations | **low с 27.10.2026** (Firefox 159) |
| Scroll snap | high |
| Scroll markers (CSS-карусели) | Limited (Chrome 135) |
| `animation-composition` | high (04.01.2026) |
| Anchor positioning | **Limited** (Chrome 157, Safari 27; Firefox частично) — №1 в Interop 2026 |

```css
/* Появление поповера/диалога без JS */
[popover], dialog {
  transition: opacity .2s, translate .2s, display .2s allow-discrete, overlay .2s allow-discrete;
  opacity: 0; translate: 0 8px;
}
[popover]:popover-open, dialog[open] { opacity: 1; translate: 0 0; }
@starting-style { [popover]:popover-open, dialog[open] { opacity: 0; translate: 0 8px; } }

/* Анимация height:auto (Chrome) — остальные просто открываются сразу */
:root { interpolate-size: allow-keywords; }
details::details-content { block-size: 0; overflow: clip; transition: block-size .3s, content-visibility .3s allow-discrete; }
details[open]::details-content { block-size: auto; }

/* Переходы между страницами MPA (Битрикс/WP/Astro), прогрессивно */
@view-transition { navigation: auto; }
.product-photo { view-transition-name: hero-photo; }
@media (prefers-reduced-motion: reduce) { @view-transition { navigation: none; } }
```

Anchor positioning с фолбэком:
```css
.trigger { anchor-name: --menu; }
@supports (position-anchor: --menu) {
  .menu { position: absolute; position-anchor: --menu;
          position-area: block-end span-inline-end;
          position-try-fallbacks: flip-block, flip-inline; }
}
/* Без поддержки — меню через Popover API (top layer) + Floating UI (~3 КБ) */
```

Scroll-driven — подробности и рецепты в wow-effects.

---

## 4. Адаптивность и мобильные
- `100dvh`/`100svh` вместо `100vh`; `env(safe-area-inset-*)` для вырезов.
- Поля ввода ≥ 16px (иначе iOS зумит).
- Hover только `@media (hover: hover) and (pointer: fine)`.
- Брейкпоинты в `rem`, компоненты — container queries; страница — media queries.
- `scroll-padding-top` под липкую шапку (WCAG 2.4.11).
- Изображения: `<picture>` AVIF → WebP → JPEG, `srcset` + `sizes`; `sizes="auto"` с `loading="lazy"` — Limited (Chrome 126, Firefox 150), безопасен как улучшение.

---

## 5. Чем заменить старые костыли
| Было | Стало |
|---|---|
| jQuery-модалка | `<dialog>` + invoker commands |
| JS-аккордеон | `<details name>` + `::details-content` |
| JS-тултип/меню | Popover API (+ anchor positioning) |
| Sass-вложенность | CSS Nesting |
| BEM-войны специфичности | `@layer` + `@scope` |
| JS ResizeObserver для карточек | container queries |
| `.has-error` на родителе через JS | `:has(:user-invalid)` |
| JS-параллакс/прогресс-бар | scroll-driven animations |
| SPA ради плавных переходов | cross-document View Transitions |
| JS-подгонка textarea | `field-sizing: content` |
| Sass `darken()` | relative colors / `color-mix()` |
Официальный помощник для агентов: **Modern Web Guidance** (Google Chrome, Apache-2.0) — https://github.com/GoogleChrome/modern-web-guidance

---

## 6. Источники (проверены 30.11.2026)
- web-features (данные Baseline): https://github.com/web-platform-dx/web-features ; explorer: https://web-platform-dx.github.io/web-features-explorer/
- MDN Baseline: https://developer.mozilla.org/en-US/docs/Glossary/Baseline/Compatibility
- Interop 2026: https://webkit.org/blog/17818/announcing-interop-2026/
- State of CSS 2025: https://2025.stateofcss.com/en-US/
- WCAG 2.2: https://www.w3.org/TR/WCAG22/ ; что нового: https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/
- Firefox 159 (scroll-driven): https://www.firefox.com/en-US/firefox/159.0/releasenotes/ ; Firefox 162 (cross-doc VT): https://developer.mozilla.org/en-US/docs/Mozilla/Firefox/Releases/162
- Chrome CSS: https://developer.chrome.com/docs/css-ui

---

## Чек-лист перед сдачей (HTML/CSS)
- [ ] Валидная семантика: один h1, ландмарки, кнопки — `<button>`, ссылки — `<a href>`.
- [ ] `lang="ru"`, title и description уникальны, canonical.
- [ ] Все картинки с `alt` и `width/height`; LCP-картинка без `loading="lazy"`.
- [ ] Формы: label, autocomplete, ошибки текстом, отдельный чекбокс согласия (ru-compliance-hosting).
- [ ] Контраст ≥ 4.5:1; фокус виден везде и не перекрыт шапкой; цели ≥ 24px (лучше 44px).
- [ ] Клавиатура: весь сценарий без мыши; Esc закрывает оверлеи.
- [ ] axe-core: 0 нарушений wcag2aa/wcag22aa на ключевых страницах.
- [ ] 320px, 390px, 768px, 1440px, зум 200% — без горизонтального скролла.
- [ ] Каждая Limited-фича обёрнута в `@supports` или безопасно деградирует; Baseline low — проверен iOS 17/18.
- [ ] `prefers-reduced-motion` и тёмная тема проверены скриншотом.
- [ ] Нет `outline: none` без замены, `transition: all`, `user-scalable=no`, `100vh` на мобильных.
