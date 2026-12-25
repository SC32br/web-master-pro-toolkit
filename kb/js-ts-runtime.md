---
name: js-ts-runtime
description: Use when writing JavaScript/TypeScript for a site or choosing its toolchain: ES2025/ES2026 features with browser status, TypeScript 7, ES modules and import maps, Web Components, WebAssembly, WebGPU, Node/Bun/Deno runtimes, bundlers (Vite 8, Rolldown, Turbopack, esbuild) and linters.
---
# JavaScript, TypeScript, рантаймы и сборка (срез 30.11.2026)

Версии сверены с npm/GitHub Releases 30.11.2026; статусы браузеров — web-features 3.48.0. [Ф] официально, [И] исследование, [П] мнение.

---

## 1. Язык: что вошло в стандарт

### ES2025 (ECMA-262 16-е изд., июнь 2025)
| Фича | Пример | Браузеры |
|---|---|---|
| Iterator helpers | `iter.map(f).filter(g).take(5).toArray()` | Baseline low 31.03.2025 |
| Set methods | `a.union(b)`, `intersection`, `difference`, `isSubsetOf` | low 11.06.2024 |
| `Promise.try` | `Promise.try(() => mayThrow())` | low 07.01.2025 |
| `RegExp.escape` | `new RegExp(RegExp.escape(userText))` | low 01.05.2025 |
| Import attributes / JSON modules | `import data from './a.json' with { type: 'json' }` | low 29.04.2025 |
| `Float16Array`, `Math.f16round` | WebGPU/ML данные | low 04.04.2025 |
| RegExp modifiers `(?i:…)`, duplicate named groups | — | в основных движках |

### ES2026 (ECMA-262 17-е изд., утверждено Ecma 30.06.2026) — ровно 7 фич [Ф]
Источник: https://ecma-international.org/news/ecma-international-approves-new-standards-14/ , спецификация https://262.ecma-international.org/17.0/
| Фича | Пример | Браузеры (web-features) |
|---|---|---|
| `Array.fromAsync` | `await Array.fromAsync(asyncGen())` | high (25.01.2024) |
| `Error.isError` | надёжная проверка между realm'ами | Limited (Chrome 134, Firefox 138; Safari — нет) |
| `Math.sumPrecise` | `Math.sumPrecise([1e17, 1, -1e17]) // 1` | low 10.04.2026 |
| `Uint8Array` base64/hex | `bytes.toBase64()`, `Uint8Array.fromHex(s)` | low 05.09.2025 |
| `Iterator.concat` | `Iterator.concat(a, b)` | low 24.03.2026 |
| `JSON.parse` source text + `JSON.rawJSON` | BigInt без потерь | в основных движках |
| `Map/WeakMap.getOrInsert(Computed)` | `cache.getOrInsertComputed(k, load)` | low 14.02.2026 |

**Не входят в ES2026** (часто путают): Temporal и `using`/`await using` — stage 4 после отсечки, ожидаются в ES2027 [И: https://blog.openreplay.com/whats-new-ecmascript-2026/].
- Temporal: Chrome 144, Firefox 139, Safari — нет → для дат пока `Intl.DateTimeFormat` или полифил `temporal-polyfill`.
- Explicit resource management: Chrome 134, Firefox 141 → в браузерном коде только через транспиляцию TS.

### Прочее полезное в браузере
- Top-level await — Baseline low только с 14.09.2026 (Safari 27 закрыл последний пробел по web-features). В модулях — можно, но не блокируй рендер.
- Import maps — high; несколько import maps — Limited.
- `structuredClone`, `Promise.withResolvers`, Array by copy (`toSorted`, `with`) — high.
- Navigation API — **low с 13.01.2026** (Firefox 147, Safari 26.2): нормальный роутинг SPA без костылей History API.
- Scheduler API (`scheduler.postTask`, `scheduler.yield()`) — Limited (Chrome 129, Firefox 142; Safari — нет). Для INP: `await (globalThis.scheduler?.yield?.() ?? new Promise(r => setTimeout(r)))`.
- `moveBefore()` — Limited (Chrome 133, Firefox 144): перенос узла без потери состояния (видео, iframe).
- `fetchLater` — Limited (Chrome 135): отправка аналитики при уходе.
- Compression Streams — high: gzip/deflate прямо в браузере.

```js
// INP: дробим долгую задачу
async function processItems(items) {
  for (const [i, item] of items.entries()) {
    render(item);
    if (i % 50 === 0) await (globalThis.scheduler?.yield?.() ?? new Promise(r => setTimeout(r, 0)));
  }
}
```

---

## 2. TypeScript
- **TypeScript 6.0** — 23.03.2026, последняя версия на JavaScript, переходная: убирает устаревшие опции [Ф: https://devblogs.microsoft.com/typescript/announcing-typescript-6-0/].
- **TypeScript 7.0** — 08.07.2026, нативный компилятор на Go (проект typescript-go), полная сборка в 8–12 раз быстрее; npm `typescript@7.0.2` [Ф: https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/].
- Путь миграции: 5.x → 6.0 (починить deprecations) → 7.0. Плагины компилятора и инструменты, зависящие от старого JS API TypeScript, проверять отдельно ❓.

Рекомендуемый `tsconfig` для сайта на Vite/Astro [П]:
```json
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "verbatimModuleSyntax": true,
    "isolatedModules": true,
    "skipLibCheck": true,
    "lib": ["ES2024", "DOM", "DOM.Iterable"],
    "types": ["vite/client"]
  }
}
```
- Node.js 22.18+/24 умеет запускать `.ts` без сборки (type stripping, только стираемый синтаксис — без `enum`/`namespace`) [И: nodejs.org/api/typescript.html, уточнить версию]. Удобно для скриптов, не для прод-сборки фронта.

---

## 3. Модули и загрузка
- Только ESM. CommonJS — для старых Node-зависимостей.
- В браузере: `<script type="module">` (отложен по умолчанию), `<link rel="modulepreload">` (high) для критичных чанков.
- Динамический `import()` для тяжёлого (3D, графики, редакторы) — по взаимодействию или `IntersectionObserver`.
- Import maps — для сайтов без сборщика (Битрикс/WP-тема):
```html
<script type="importmap">{ "imports": { "gsap": "/js/vendor/gsap.min.js" } }</script>
<script type="module">import { gsap } from 'gsap';</script>
```
- Не тянуть библиотеки с зарубежных CDN (unpkg/jsdelivr) на российских сайтах: доступность и 152-ФЗ (IP посетителя уходит за рубеж) → хостить у себя [П].

---

## 4. Web Components
| Что | Статус |
|---|---|
| Custom Elements v1, Shadow DOM, `<template>`, `<slot>` | high |
| Declarative Shadow DOM (`<template shadowrootmode="open">`) | **high с 20.08.2026** — SSR веб-компонентов без JS |
| Scoped custom element registries | Interop 2026, Limited |
| `:has-slotted` | Limited (Firefox 136) |
| Lit | 3.3.3 (14.05.2026), ~5–6 КБ |

Где уместны: виджеты, которые встраиваются в любой движок (калькулятор стоимости дивана в шаблон Битрикса, конфигуратор на Tilda через HTML-блок). Минусы: SEO-контент внутри Shadow DOM без DSD не виден ботам без JS → важный текст держать в light DOM или DSD.

```html
<price-calc data-base="42900">
  <template shadowrootmode="open">
    <style>:host{display:block}</style>
    <slot></slot>
  </template>
  <p>Цена от 42 900 ₽</p> <!-- виден ботам и без JS -->
</price-calc>
<script type="module">
customElements.define('price-calc', class extends HTMLElement {
  connectedCallback() { /* интерактив поверх уже отрисованного HTML */ }
});
</script>
```

---

## 5. WebAssembly
- Wasm MVP, SIMD, threads, Wasm GC, exceptions — в основных браузерах [Ф: https://webassembly.org/features/].
- JSPI (JavaScript Promise Integration) — в Interop 2026; Limited.
- Когда нужен на сайте: обработка изображений на клиенте (сжатие перед загрузкой — так делает WordPress 7.1 в медиатеке), 3D-физика (Spline физика — wasm ~570 КБ gzip по нашему замеру), Rive/dotLottie рантаймы (WASM 288–376 КБ br). Для обычного сайта Wasm почти не нужен [П].
- Wasm-файлы: отдавать с `Content-Type: application/wasm` (иначе нет streaming-компиляции), brotli, долгий кеш.

---

## 6. WebGPU
- Статус: Chrome/Edge (Windows, macOS, ChromeOS с 113; Android 121+), Safari 26 (macOS/iOS/iPadOS/visionOS 26), Firefox 141+ на Windows, 145+ на Apple Silicon; Linux/Android Firefox — нет [Ф: https://web.dev/blog/webgpu-supported-major-browsers , https://github.com/gpuweb/gpuweb/wiki/implementation-status]. По web-features фича целиком — Limited (нет Firefox на всех платформах).
- Язык шейдеров — WGSL. В Three.js — TSL (пишешь на JS, компилируется в WGSL или GLSL).
- Всегда фолбэк: `if (!navigator.gpu) → WebGL2` (Three.js `WebGPURenderer` делает это сам).
```js
const adapter = await navigator.gpu?.requestAdapter();
if (!adapter) { /* WebGL2 путь или статичный постер */ }
```
- Подробные рецепты 3D/шейдеров — в wow-effects.

---

## 7. Рантаймы
| Рантайм | Версия (30.11.2026) | Статус | Для сайта |
|---|---|---|---|
| **Node.js 26** «Lithium» | 26.13.1 | **Active LTS с 28.10.2026**, до 30.04.2029 | новые проекты |
| Node.js 24 «Krypton» | 24.x | Maintenance LTS с 20.10.2026, до 30.04.2028 | ок |
| Node.js 22 «Jod» | 22.x | Maintenance до 30.04.2027 | обновить в 2027 |
| Node.js 20 | — | **EOL 30.04.2026** | срочно обновлять |
| Bun | 1.4.5 (19.11.2026) | стабилен | быстрый install/test; совместимость с Node-пакетами проверять |
| Deno | 2.9.8 (21.10.2026) | стабилен | npm-совместим; хорош для скриптов и edge |
Источник графика Node: https://github.com/nodejs/release#release-schedule (schedule.json).
Требования фреймворков: Lighthouse 13 — Node 22.19+; Nuxt 5 — Node 22.22+/24.15+; React Router 8 — Node 22.22+ [Ф].
На российском VPS: Node через `fnm`/`nvm` или официальный пакет NodeSource; процесс — systemd или PM2; перед — nginx/Caddy.

---

## 8. Сборщики и инструменты
| Инструмент | Версия | Роль |
|---|---|---|
| **Vite 8** | 8.4.0 (26.11.2026); 8.0 — 12.03.2026 | Сборщик по умолчанию; с 8.0 бандлер — **Rolldown** (Rust) вместо esbuild+Rollup [Ф: https://vite.dev/blog/announcing-vite8] |
| **Rolldown** | 1.3.4 (26.11.2026); 1.0 — 07.05.2026 | Rollup-совместимый бандлер на Rust [Ф: https://voidzero.dev/posts/announcing-rolldown-1-0] |
| **Turbopack** | в Next.js 16 | Стабилен и **по умолчанию в Next 16** для dev и build; откат — `--webpack` [Ф: https://nextjs.org/blog/next-16] |
| esbuild | 0.28.x | Быстрые одиночные сборки, замер веса |
| Rspack/Rsbuild | — | Webpack-совместимая замена на Rust (для старых webpack-проектов) |
| Biome | 2.6.9 | Линтер + форматтер (замена ESLint+Prettier) |
| Oxc (oxlint, oxfmt) | oxlint 1.96 (30.11.2026) | Очень быстрый линтер (VoidZero) |
| Vitest | — | Тесты (Vite-нативные) |
| Playwright | 1.65.1 | E2E и скриншоты |

Сборка для сайта на Битриксе/WordPress (без фреймворка) [П]:
```js
// vite.config.ts — собираем JS/CSS темы в /local/templates/main/dist
import { defineConfig } from 'vite';
export default defineConfig({
  build: {
    outDir: 'local/templates/main/dist',
    manifest: true,              // PHP читает manifest.json и подставляет хеш-имена
    rollupOptions: { input: { app: 'src/app.ts', catalog: 'src/catalog.ts' } },
    target: 'es2022',
    cssCodeSplit: true
  }
});
```

Замер веса зависимости до добавления (как мы мерили в wow-effects):
```bash
cd /tmp/sz && npm i --no-save esbuild <pkg>
echo 'import {x} from "<pkg>"; console.log(x)' > e.js
npx esbuild e.js --bundle --minify --format=esm --outfile=o.js && gzip -9c o.js | wc -c
```

---

## 9. Безопасность цепочки поставок
- Фиксировать версии (lockfile), `npm ci` в CI.
- Новая зависимость: лицензия, дата последнего релиза, число мейнтейнеров, `npm audit`/Snyk/Semgrep (скилл secure-dependency-health-check).
- Не ставить пакеты с postinstall-скриптами без чтения; `npm i --ignore-scripts` для подозрительных.
- Next.js регулярно выпускает security-релизы (ноябрь 2026: утечки кеша при `use cache`) → подписка на https://nextjs.org/blog и GitHub Security Advisories [Ф].
- CSP: Astro 6+ генерирует CSP сам; для остальных — `script-src 'self'` + nonce/hash.

---

## Источники
- ES2026: https://262.ecma-international.org/17.0/ ; финальные предложения TC39: https://github.com/tc39/proposals/blob/main/finished-proposals.md
- TypeScript 7: https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/
- Node release schedule: https://github.com/nodejs/release
- Vite 8: https://vite.dev/blog/announcing-vite8 ; Rolldown 1.0: https://voidzero.dev/posts/announcing-rolldown-1-0
- Next.js 16 / Turbopack: https://nextjs.org/blog/next-16
- WebGPU: https://web.dev/blog/webgpu-supported-major-browsers
- Web Components DSD: https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/template#shadowrootmode

## Чек-лист перед сдачей (JS/TS)
- [ ] TypeScript strict, `tsc --noEmit` без ошибок; сборка на Node 24/26 LTS.
- [ ] Нет фич Limited без проверки (`Error.isError`, Temporal, `using`, Scheduler API) или есть фолбэк/транспиляция.
- [ ] JS первого экрана ≤ 150 КБ сжатого; тяжёлое — через `import()` по видимости/взаимодействию.
- [ ] Нет долгих задач > 50 мс на клик (DevTools Performance); INP ≤ 200 мс.
- [ ] Контент и цены не зависят от JS (проверка `curl` без JS).
- [ ] Библиотеки хостятся у себя, без зарубежных CDN; Wasm с `application/wasm`.
- [ ] Lockfile в репозитории, `npm audit` без high/critical, лицензии совместимы.
- [ ] Линтер (Biome/oxlint) и тесты (Vitest/Playwright) зелёные.
- [ ] Ошибки JS в консоли: 0 на ключевых страницах.
