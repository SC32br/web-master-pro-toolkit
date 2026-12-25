---
name: design-trends-2026
description: Use when a client asks for a modern, award-level or "wow" look, or when choosing visual direction: 2026 web design trends with live Awwwards/FWA examples, how each signature effect is technically built (stack, weights, tricks), what is cheap vs expensive, and how to adapt award-site ideas to a fast commercial site.
---
# Тренды веб-дизайна 2026: живые примеры и как это сделано

Срез 30.11.2026. Разборы — по открытым источникам (teardown-статьи, исходники страниц, Wappalyzer-подобный анализ), цифры загрузки — из этих разборов ❓ (перемерять перед ссылкой клиенту). Технические рецепты — в wow-effects. [Ф] официально, [И] исследование, [П] мнение.

## 0. Что реально стоит за наградами (статистика)
EXHIBITA (анализ стека 31 актуального победителя, 30.11.2026) [И: https://exhibita.design/stack.html]:
- **GSAP** — 16 из 31 (52%); **WebGL/Three.js** — 13; **Webflow** — 7.
- Типовой стек: Three.js + GSAP/ScrollTrigger + Lenis + свои шейдеры.
- CSS scroll-driven animations — «бесплатная опция», которой пользуются всё чаще.
- Растут: переходы между страницами (View Transitions / Barba-подобные); **звук** — почти пустая ниша.
Вывод для коммерции [П]: 80% «наградного» ощущения дают типографика, ритм, переходы и 1–2 точных движения; 3D — дорогие 20%.

## 1. Живые примеры и разборы

### 1.1 Lando Norris — Awwwards Site of the Year 2025 (OFF+BRAND)
- Стек: **Webflow** + three.js r174 + GSAP ScrollTrigger + Lenis + **Rive** (canvas-lite) + Draco (геометрия) + KTX2 (текстуры) + MSDF-шрифты в WebGL [И: rickcreates.com разбор; исходники].
- Первая загрузка ~5.3 МБ, при этом **CLS 0** ❓.
- Как сделано: 3D-шлем — glTF с Draco, текстуры KTX2 (сжатые на GPU), текст внутри 3D через MSDF (чёткий на любом масштабе); скролл ведёт timeline GSAP; интерактивные элементы — Rive-стейт-машины.
- Что взять коммерции: связка «скролл → timeline» и аккуратная типографика; 5 МБ — нет.

### 1.2 Messenger by abeto — Developer Site of the Year 2025
- Свой движок поверх three.js: `three-mesh-bvh` (быстрые столкновения/рейкасты), outline post-processing (обводка в стиле cel-shading), мультиплеер через **WebSockets + protobuf** [И].
- Урок: «вау» = игровой опыт; для сайта услуг неприменимо, для промо бренда — да, с бюджетом.

### 1.3 Igloo Inc — Site of the Year 2024
- **Svelte** + three.js r165 + KTX2, ~15 МБ ассетов ❓; процедурные ледяные формы, шейдеры преломления [И].
- Урок: огромные сцены грузятся поэтапно с прелоадером-историей; прелоадер — часть дизайна.

### 1.4 Heron AI (Bearplus) — Awwwards SOTD 12.10.2026 — **анти-пример по скорости**
- Webflow + GSAP 3.12 (ScrollTrigger, SplitText) + Lenis + Barba.js.
- Первый экран 7.5–8.7 с, CLS 0.10–0.12 (по нашему замеру в round 1 ❓).
- Урок: награда ≠ хороший сайт. Тот же визуал можно сделать с LCP < 2.5 с: текст видим сразу, SplitText после `fonts.ready`, Barba → View Transitions.

### 1.5 IVRESS (Utsubo) — FWA Site of the Month, май 2026
- three.js **WebGPURenderer** с фолбэком WebGL, шейдеры на **TSL**, фигура из ~15 000 частиц, запечённая в Blender (позиции в текстуре), аудио-реактивность [И: https://utsubo.com/blog/best-threejs-websites-2026].
- Как сделано: позиции частиц хранятся в float-текстуре (DataTexture), compute/vertex-шейдер интерполирует между «формами»; звук — Web Audio API `AnalyserNode` → uniform.

### 1.6 Chande Bootcamp 2026 — Awwwards SOTD 30.11.2026 ❓
- Свежий пример дня; стек проверять на месте перед цитированием (Awwwards → страница сайта → «Technologies»).

Где смотреть самому: https://www.awwwards.com/websites/ , https://thefwa.com/ , https://godly.website/ , https://www.webgpu.com/showcase/ , https://exhibita.design/ .

## 2. Тренды 2026 и как каждый собрать

| # | Тренд | Как выглядит | Как сделано (технически) | Цена |
|---|---|---|---|---|
| 1 | **Крупная типографика + kinetic type** | гигантские заголовки, буквы выезжают по строкам | SplitText `mask:'lines'` + `yPercent` (wow §3.4); вариативные шрифты с анимацией `font-variation-settings` | дёшево |
| 2 | **Скролл-сторителлинг** | секции закрепляются, картинки сменяются по скроллу | GSAP ScrollTrigger `pin`+`scrub` или CSS `view()` | средне |
| 3 | **Переходы между страницами** | фото товара «перелетает» в карточку | View Transitions (`view-transition-name`), cross-doc `@view-transition` | дёшево |
| 4 | **3D-герой / WebGL-фон** | вращающийся объект, жидкий градиент | three/ogl, glTF+Draco+KTX2, фрагментный шейдер | дорого |
| 5 | **WebGPU-частицы** | десятки тысяч точек, складывающихся в форму | three/webgpu + TSL compute, фолбэк WebGL | очень дорого |
| 6 | **Bento-сетки** | карточки разного размера, как в Apple-презентациях | CSS Grid + subgrid + container queries; hover — `transform` | дёшево |
| 7 | **Тёплый минимализм / «бумага»** | зернистость, тёплые нейтральные, мягкие тени | SVG `feTurbulence` шум как фон (data-URI), OKLCH-палитра, `light-dark()` | дёшево |
| 8 | **Glass / «liquid glass»** (после Apple iOS 26) | матовое стекло, преломление | `backdrop-filter: blur() saturate()`; преломление — SVG `feDisplacementMap` (Chromium) или шейдер | дёшево–средне; тяжело на слабых GPU |
| 9 | **Микроинтеракции** | кнопки «дышат», иконки оживают | CSS `@starting-style`, `transition-behavior`, Rive/dotLottie | дёшево |
| 10 | **Магнитный курсор / custom cursor** | кнопка тянется к курсору | 20 строк JS (wow §3.15), только `pointer: fine` | дёшево |
| 11 | **Звук** | тихий эмбиент, клики | Web Audio API, включение по действию, кнопка mute | ниша |
| 12 | **Скруглённые формы нового типа** | «squircle», скошенные углы | `corner-shape: squircle` (Limited, Chromium) + фолбэк `border-radius`; `shape()` для clip-path (Baseline low 24.02.2026) | дёшево |
| 13 | **Адаптивный тёмный режим** | — | `color-scheme: light dark`, `light-dark()` (Baseline high 13.11.2026) | дёшево |
| 14 | **ИИ-визуал** (генерированные фото/видео) | — | генерация + ретушь; на коммерции — только реальные фото товара | — |

### Рецепт: зерно «бумаги» без картинки
```css
.paper { background-color: oklch(97% 0.01 80);
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='200' height='200'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.8' numOctaves='3'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='.06'/%3E%3C/svg%3E"); }
```
### Рецепт: стекло с фолбэком
```css
.glass { background: rgb(255 255 255 / .7); border: 1px solid rgb(255 255 255 / .4); border-radius: 24px; }
@supports (backdrop-filter: blur(1px)) {
  .glass { background: rgb(255 255 255 / .18); backdrop-filter: blur(16px) saturate(160%); }
}
@media (prefers-reduced-transparency: reduce) { .glass { background: rgb(255 255 255 / .92); backdrop-filter: none; } }
```
`prefers-reduced-transparency` — Limited (Chromium) ❓, фолбэк безвреден.
### Рецепт: bento-сетка
```css
.bento { display: grid; gap: 16px; grid-template-columns: repeat(4, 1fr); grid-auto-rows: 180px; }
.bento > .big { grid-column: span 2; grid-row: span 2; }
@container (max-width: 640px) { .bento { grid-template-columns: 1fr 1fr; } .bento > .big { grid-column: span 2; grid-row: span 1; } }
```
### Рецепт: анимированный вариативный шрифт при наведении
```css
.nav a { font-variation-settings: 'wght' 400; transition: font-variation-settings .3s; }
.nav a:hover { font-variation-settings: 'wght' 700; }   /* ширина меняется → резервировать место или использовать моноширинную ось */
```

## 3. Как переносить «наградное» на быстрый коммерческий сайт [П]
1. Взять **идею движения**, а не стек: что двигается, когда и зачем.
2. Заменить: Barba → View Transitions; JS-параллакс → CSS `view()`; 3D-герой → видео AV1 ≤ 1.5 МБ с постером или ogl-шейдер 12 КБ; Lenis → нативный скролл.
3. Оставить 1 сильный момент на странице (герой или ключевая секция), остальное — спокойно.
4. Перед согласованием показывать клиенту цену эффекта: КБ, мс LCP, риск на слабых телефонах (таблица wow §1).
5. Мебель/интерьер: лучшие «вау» — крупное фото материала с плавным zoom, переход фото → карточка (VT), 3D/AR-просмотр по кнопке (`<model-viewer>`), конфигуратор цвета обивки (замена текстуры, а не перерисовка).

## 4. Для дизайн-брифа: вопросы клиенту
- 3 сайта-референса и что именно нравится (движение? шрифт? цвет?).
- Аудитория и устройства (Метрика: доля мобильных, модели).
- Главное действие (заявка/покупка) — эффект не должен ему мешать.
- Готовность платить скоростью за эффект (да/нет, сколько).
- Есть ли 3D-модели/фото товаров нужного качества.

## Источники
- Awwwards Annual Awards 2025: https://www.awwwards.com/annual-awards-2025/
- Awwwards сайты дня: https://www.awwwards.com/websites/
- FWA: https://thefwa.com/
- EXHIBITA stack: https://exhibita.design/stack.html
- Utsubo, лучшие three.js сайты 2026: https://utsubo.com/blog/best-threejs-websites-2026
- WebGPU showcase: https://www.webgpu.com/showcase/
- Godly (с 2026 редиректит на recent.design): https://godly.website/
- Разборы Rick Creates: https://rickcreates.com/

## Чек-лист перед сдачей (дизайн)
- [ ] У каждого «вау» есть цель (что оно продаёт) и цена (КБ, мс), согласованная с клиентом.
- [ ] Один сильный момент на страницу; остальные эффекты лёгкие (CSS).
- [ ] Референс с наградой проверен на скорость; не копируем его вес.
- [ ] Типографика: вариативный шрифт self-host, кириллица проверена во всех начертаниях.
- [ ] Цвета в OKLCH, контраст текста ≥ 4.5:1 (в том числе на стекле и поверх видео).
- [ ] Тёмная тема/`light-dark()` — если заявлена, проверена на всех блоках.
- [ ] Фолбэки: стекло без `backdrop-filter`, `corner-shape` → `border-radius`, 3D → постер.
- [ ] Reduced-motion и reduced-transparency проверены.
- [ ] Мобильная версия задумана отдельно, а не «ужата».
- [ ] Финальная проверка — скилл frontend-acceptance / site-visual-review (скриншоты desktop + iPhone + Android).
