---
name: frameworks
description: Use when choosing or working in a JS meta-framework (Astro 7, Next.js 16, Nuxt 4, SvelteKit 3, React Router 8, Remix 3, Qwik, Solid 2): rendering models, islands, caching, routing, data fetching, starter commands, and SEO/AI-bot pitfalls.
---
# Мета-фреймворки 2026: как устроены, когда что брать, где ломается SEO

Версии — npm, 30.11.2026. [Ф] официально, [И] исследование, [П] мнение.

## 0. Шпаргалка выбора [П]
| Задача | Брать | Почему |
|---|---|---|
| Лендинг, визитка, каталог без корзины, блог, документация | **Astro 7** | HTML по умолчанию, 0 КБ JS, острова; №1 по удовлетворённости в State of JS 2025 [И] |
| Каталог с ценами/остатками из 1С | Astro 7 (SSR + route cache) или Next 16 (Cache Components) | кеш с инвалидацией по тегу |
| Личный кабинет, сложные формы, SaaS | **Next.js 16** (React) / **Nuxt 4** (Vue) | экосистема, рынок разработчиков |
| Команда знает Vue | Nuxt 4 | — |
| Максимум лёгкости, маленькая команда | SvelteKit 3 | маленький бандл, №2 по удовлетворённости [И] |
| SPA-наследие на React Router / Remix 2 | React Router 8 (framework mode) | эволюция без переписывания |
| Эксперименты, сверхнизкий JS | Qwik (1.x стабилен, 2.0 — RC), Solid 2 | маленькое сообщество, новые мажоры |
Не брать для публичного сайта: чистый CSR SPA (Vite + React без SSR) — ИИ-боты видят пустую страницу.

## 1. Модели рендеринга (общие понятия)
| Модель | HTML появляется | SEO/GEO | Где |
|---|---|---|---|
| SSG (prerender) | при сборке | идеально | Astro по умолчанию, `next build` для статических маршрутов, `nuxt generate`, SvelteKit `prerender = true` |
| SSR | на каждый запрос | отлично (если TTFB ок) | все |
| ISR / route cache / SWR | из кеша, фоновое обновление | отлично | Next (revalidate/`use cache`), Astro 7 `Astro.cache`, Nuxt routeRules `swr`/`isr` |
| PPR (частичный пререндер) | статическая оболочка сразу, динамика стримится | хорошо, если важный контент в оболочке | Next 16 Cache Components |
| Islands | HTML + точечная гидратация | отлично | Astro, Fresh; server islands — Astro |
| Streaming SSR | частями | контент внутри `Suspense` может прийти поздно → проверять, что видит бот | Next, Nuxt, SvelteKit, Remix 3 |
| CSR | после JS | **плохо**: GPTBot/ClaudeBot/PerplexityBot JS не исполняют [И: Vercel/MERJ 12.2024; логи до 11.2026] | — |

Правило проверки: `curl -s -A "GPTBot" https://site/page | grep -c "Цена"` и то же для JSON-LD. Если 0 — контент не в HTML.

---

## 2. Astro 7
- Версия 7.4.13 (18.11.2026); 7.0 — 22.06.2026; 6.0 — 10.03.2026; лицензия MIT. С 16.01.2026 команда — в Cloudflare, проект остаётся открытым и платформонезависимым [Ф: https://astro.build/blog/joining-cloudflare/].
- Astro 6: новый `astro dev` на Vite Environment API, встроенные **Fonts API** и **CSP**, стабильные Live Content Collections, экспериментальный Rust-компилятор [Ф: https://astro.build/blog/astro-6/].
- Astro 7: **Vite 8 (Rolldown)**, Rust-компилятор `.astro`, Rust-обработка Markdown/MDX, queued rendering, **route caching стабилен** (`Astro.cache`/`context.cache`), Advanced Routing через `src/fetch.ts`, `compressHTML: 'jsx'` по умолчанию (внимание: пробелы между инлайн-элементами!), фоновый dev-сервер для ИИ-агентов (`astro dev --background`, `astro dev stop|status|logs`) [Ф: https://astro.build/blog/astro-7/ , https://github.com/withastro/astro/releases/tag/astro@7.0.0].

Старт:
```bash
npm create astro@latest my-site -- --template minimal --typescript strict
npx astro add sitemap mdx node   # node-адаптер для SSR на своём VPS
```

Острова и директивы:
```astro
---
import Calc from '../components/Calc.tsx';
import Reviews from '../components/Reviews.astro';
const { product } = Astro.props;
---
<h1>{product.name}</h1>               <!-- чистый HTML -->
<p class="price">{product.price} ₽</p>
<Calc client:visible base={product.price} />   <!-- JS грузится, когда виден -->
<Reviews server:defer>                <!-- server island: дорисуется отдельным запросом -->
  <p slot="fallback">Загружаем отзывы…</p>
</Reviews>
```
Директивы: `client:load` (сразу), `client:idle`, `client:visible`, `client:media="(max-width: 50em)"`, `client:only="react"` (без SSR — не для SEO-контента).

Контент:
```ts
// src/content.config.ts
import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';
export const collections = {
  products: defineCollection({
    loader: glob({ pattern: '**/*.md', base: './src/content/products' }),
    schema: z.object({ name: z.string(), price: z.number(), photo: z.string() })
  })
};
```
Live Content Collections (стабильны с 6.0) — данные из внешнего API (1С/Битрикс) без пересборки.

Кеш маршрутов (7.x):
```astro
---
Astro.cache.set({ maxAge: 300, swr: 3600, tags: ['catalog'] }); // ❓ точную сигнатуру сверить в docs.astro.build/en/guides/caching/
---
```
Подводные камни: `compressHTML: 'jsx'` склеивает пробелы; изображения — через `astro:assets` (`<Image>`, AVIF/WebP, размеры); Cloudflare-адаптер в РФ не нужен — Node-адаптер или статика на nginx.

---

## 3. Next.js 16
- 16.4.6 (09.11.2026, Active LTS); 16.5 RC — 28.11.2026; 15.5 — Maintenance LTS. MIT [Ф: https://github.com/vercel/next.js/releases].
- Главное в 16 [Ф: https://nextjs.org/blog/next-16]:
  - **Turbopack** стабилен и по умолчанию (dev и build), откат `--webpack`.
  - **Cache Components**: `cacheComponents: true`, кеш только явный через `"use cache"`, `cacheLife`, `cacheTag`; PPR по умолчанию в App Router. Рекомендуется вместе с `partialPrefetching: true` [Ф: docs cacheComponents].
  - **`proxy.ts`** вместо `middleware.ts` (Node-рантайм); middleware для Edge — deprecated.
  - React Compiler — стабильная поддержка (`reactCompiler: true`), не включён по умолчанию.
  - Next.js DevTools MCP.
- Безопасность: ноябрь 2026 — security-релиз 16.4.5/15.5.29 (утечка кеша между тенантами при `use cache` + `unstable_cache`, отравление общей оболочки при self-host) [Ф: https://nextjs.org/blog/november-2026-security-release]. При self-host — обновлять сразу.

Старт:
```bash
npx create-next-app@latest my-app --ts --app --eslint --tailwind --src-dir
```

Данные и кеш:
```tsx
// app/catalog/[slug]/page.tsx
import { cacheLife, cacheTag } from 'next/cache';
async function getProduct(slug: string) {
  'use cache';
  cacheLife('hours');
  cacheTag(`product:${slug}`);
  const r = await fetch(`${process.env.API}/products/${slug}`);
  return r.json();
}
export async function generateMetadata({ params }) {
  const p = await getProduct((await params).slug);
  return { title: `${p.name} — купить`, description: p.short, alternates: { canonical: `/catalog/${p.slug}` } };
}
export default async function Page({ params }) {
  const p = await getProduct((await params).slug);
  return (<article><h1>{p.name}</h1><p>{p.price} ₽</p>
    <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify({ '@context':'https://schema.org','@type':'Product', name:p.name, offers:{ '@type':'Offer', price:p.price, priceCurrency:'RUB' } }) }} />
  </article>);
}
// инвалидация из вебхука 1С: revalidateTag(`product:${slug}`)
```
Подводные камни SEO: контент внутри `<Suspense>` со стримингом может не попасть в HTML для простых ботов → цены/описание — вне Suspense или в статической оболочке; `next/image` по умолчанию даёт lazy — на LCP-картинке `preload` (в Next 16 `priority` помечен deprecated в пользу `preload` ❓ сверить в docs next/image); `next/font/google` скачивает шрифт при сборке и хостит у себя — ок для 152-ФЗ, но в РФ сборка может не дотянуться до Google → `next/font/local`.
Self-host в РФ: `output: 'standalone'`, Node 24/26, PM2/systemd, nginx; кеш `use cache` — по умолчанию в памяти процесса, для нескольких инстансов нужен общий cache handler ❓.

---

## 4. Nuxt 4
- 4.7.1 (30.11.2026); 4.0 — 15.07.2025. Nuxt 3 — EOL 31.07.2026. Nuxt 5 — «Q4 2026 (оценка)», не вышел; Nitro v3 — RC [Ф: https://github.com/nuxt/nuxt/blob/main/docs/5.community/6.roadmap.md].
- 4.6: `future.compatibilityVersion: 5` включает поведение Nuxt 5; 4.7: можно собрать на Nitro v3 (экспериментально) [Ф: https://github.com/nuxt/nuxt/releases/tag/v4.7.0].
- Структура: `app/` (страницы, компоненты), `server/` (API на Nitro), `shared/`.

Старт и рендеринг:
```bash
npm create nuxt@latest my-site
```
```ts
// nuxt.config.ts
export default defineNuxtConfig({
  compatibilityDate: '2026-11-30',
  routeRules: {
    '/': { prerender: true },
    '/catalog/**': { swr: 600 },        // кеш 10 мин с фоновым обновлением
    '/account/**': { ssr: false },      // кабинет можно без SSR
    '/old-sofas/**': { redirect: { to: '/catalog/sofas/**', statusCode: 301 } }
  },
  modules: ['@nuxt/image', '@nuxt/fonts']
});
```
```vue
<script setup lang="ts">
const { data: product } = await useFetch(`/api/products/${useRoute().params.slug}`);
useSeoMeta({ title: () => product.value?.name, description: () => product.value?.short });
</script>
```
Камни: `useFetch` vs `$fetch` (второй в setup = двойной запрос); `@nuxt/fonts` по умолчанию тянет с провайдеров — для РФ `provider: 'local'`; перед Nuxt 5 — прогнать `compatibilityVersion: 5` на ветке.

---

## 5. SvelteKit 3 (Svelte 5)
- @sveltejs/kit 3.4.1 (25.11.2026); 3.0 — 01.10.2026; Svelte 5.59 [Ф: https://svelte.dev/blog/sveltekit-3-is-here].
- Изменения 3.0: конфиг переехал из `svelte.config.js` в `vite.config.ts` (плагин `sveltekit({...})`), алиас `$lib` → `#lib` (subpath imports), улучшены env и обработка ошибок; remote functions (`query`, `form`, `command`, `prerender`) — всё ещё experimental, нужны `compilerOptions.experimental.async` + `experimental.remoteFunctions` [Ф: https://svelte.dev/docs/kit/migrating-to-sveltekit-3].
```bash
npx sv create my-app
npx sv migrate sveltekit-3 --tasks all --confirm   # миграция с 2.x
```
```ts
// src/routes/catalog/[slug]/+page.server.ts
export const prerender = 'auto';
export async function load({ params, fetch, setHeaders }) {
  setHeaders({ 'cache-control': 'public, max-age=300, stale-while-revalidate=3600' });
  return { product: await (await fetch(`/api/products/${params.slug}`)).json() };
}
```
Деплой в РФ: `@sveltejs/adapter-node` 6.0.6 (npm 30.11.2026) или `adapter-static`.

---

## 6. React Router 8 и Remix 3 (это разные вещи!)
- **React Router 8** — 8.5.3 (24.11.2026); 8.0 — 17.06.2026: минимум изменений, только ESM, требования Node 22.22+, React 19.2.7+, Vite 7+; v7 ещё получает исправления (7.18.7) [Ф: https://remix.run/blog/react-router-v8]. Framework mode = наследник Remix 2: `loader`/`action`, SSR/SPA/prerender.
```bash
npx create-react-router@latest my-app
```
```ts
// react-router.config.ts
export default { ssr: true, async prerender() { return ['/', '/about', '/catalog']; } };
```
- **Remix 3** — 3.0 вышел 01.10.2026 (npm `remix@3.3.0` от 19.11.2026). Это **не React**: свой компонентный рантайм `remix/component` (замыкания + `handle.update()`), роуты/контроллеры/middleware на Web API (Request/Response), встроенные БД-миграции, unbundled asset server, всё в одном пакете `remix` [Ф: https://remix.run/blog/remix-3-release-candidate , https://docs.remix.run/api/component/]. Для клиентских сайтов в 2026 — экзотика, рынок исполнителей минимальный [П].

---

## 7. Qwik и Solid
- **Qwik**: стабильный 1.20.4 (`@builder.io/qwik`); Qwik 2.0 — RC5 (09.11.2026), пакет переименован в `@qwik.dev/core` [Ф: npm]. Resumability — почти нулевой JS на старте. Брать только при сильной причине и с запасом на миграцию 1→2.
- **Solid 2.0** — вышел 17.11.2026 (solid-js 2.0.4 от 25.11.2026) [Ф: https://github.com/solidjs/solid/releases/tag/solid-js%402.0.0]. Мелкозернистые сигналы, лидер удовлетворённости среди UI-библиотек [И: State of JS 2025]. SolidStart — мета-фреймворк. Мажор свежий → экосистема догоняет.
- **TanStack Start** (`@tanstack/react-start` 1.170.0, npm 30.11.2026) — растущая альтернатива Next на React [И].

---

## 8. SEO и ИИ-боты: общие ловушки во всех фреймворках
1. Контент, цены, наличие, отзывы, FAQ, JSON-LD — в первичном HTML. Не в `client:only`, не в `useEffect`, не после стриминга за `Suspense`.
2. `<title>`, `description`, `canonical`, `hreflang` — серверно (Metadata API / `useSeoMeta` / `<svelte:head>` / Astro `<head>`).
3. Пагинация и фильтры каталога — реальные URL (`/catalog/divany/?page=2`), не только состояние в JS.
4. 404 — настоящий HTTP 404 (не 200 со «страница не найдена»); 301 — серверные (routeRules, `redirects` в next.config, nginx).
5. Ссылки — `<a href>`; клиентский роутер не должен заменять их на onClick.
6. sitemap.xml и robots.txt генерируются (Astro `@astrojs/sitemap`, Next `app/sitemap.ts`, Nuxt `@nuxtjs/sitemap`).
7. Яндекс: умеет рендерить JS (бета, настройка в Вебмастере «Рендеринг страниц JavaScript»), но для сайтов с SSR выбирать «Не рендерить» [Ф: https://yandex.ru/support/webmaster/ru/yandex-indexing/rendering]. Не полагаться на рендер.
8. Гидратация не должна менять видимый текст (иначе CLS и «мигание»).
9. Изображения через компонент фреймворка (размеры, AVIF, lazy кроме LCP).
10. Self-host шрифтов (152-ФЗ, доступность Google из РФ).

## 9. Деплой на российский VPS (общий шаблон) [П]
```nginx
server {
  listen 443 ssl http2; server_name example.ru;
  root /var/www/site/dist;                 # статика SSG
  location /_astro/ { expires 1y; add_header Cache-Control "public, immutable"; }
  location / { try_files $uri $uri/index.html @ssr; }
  location @ssr { proxy_pass http://127.0.0.1:4321; proxy_set_header Host $host; }
  brotli on; brotli_types text/css application/javascript application/json image/svg+xml;
}
```
Процесс Node — systemd unit с `Restart=always`; деплой — артефакт сборки + атомарный симлинк `current → releases/<дата>`, откат = переключить симлинк.

## Источники
- State of JS 2025 meta-frameworks: https://2025.stateofjs.com/en-US/libraries/meta-frameworks/
- Astro: https://docs.astro.build/ ; https://astro.build/blog/astro-7/
- Next.js 16: https://nextjs.org/blog/next-16 ; https://nextjs.org/docs
- Nuxt: https://nuxt.com/docs ; roadmap (ссылка выше)
- SvelteKit 3: https://svelte.dev/blog/sveltekit-3-is-here
- React Router 8: https://remix.run/blog/react-router-v8 ; Remix 3: https://docs.remix.run/
- Solid: https://github.com/solidjs/solid/releases ; Qwik: https://qwik.dev/
- ИИ-боты и JS: https://vercel.com/blog/the-rise-of-the-ai-crawler ; https://github.com/stemolti/doesitcrawl

## Чек-лист перед сдачей (фреймворк)
- [ ] Выбор фреймворка обоснован таблицей §0; версия — актуальная LTS/стабильная, не RC.
- [ ] Каждый маршрут имеет явную стратегию: SSG / SSR / кеш (TTL, теги, инвалидация из 1С/CMS).
- [ ] `curl -A GPTBot` видит H1, цену, описание и JSON-LD на 3 типовых страницах.
- [ ] Метаданные, canonical, sitemap, robots, 404, 301 — серверные.
- [ ] Нет `client:only`/CSR для SEO-контента; гидратация без CLS.
- [ ] Шрифты и изображения через встроенные API, self-host.
- [ ] Security-обновления фреймворка применены (особенно Next.js self-host).
- [ ] Сборка воспроизводима (`npm ci && npm run build`), есть команда отката деплоя.
- [ ] Lighthouse/CWV на мобильном профиле в зелёной зоне на главной, каталоге и карточке.
