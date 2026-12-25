---
name: perf-seo-geo-dev
description: Use when implementing performance and search visibility as a developer: Core Web Vitals (LCP/INP/CLS) fixes, images, fonts, caching and compression (brotli/zstd), CDN in Russia, schema.org JSON-LD, HTML that AI crawlers can read, Yandex JS rendering, 301 migrations, speculation rules and bfcache, Lighthouse 13 and Playwright checks.
---
# Скорость, SEO и GEO глазами разработчика (срез 30.11.2026)

Аудитор (бот SEO/GEO) находит проблемы и пишет findings.json; этот скилл — **как их исправить в коде**. [Ф] официально, [И] исследование, [П] мнение.

## 1. Core Web Vitals — пороги и измерение
| Метрика | Хорошо | Плохо | Что измеряет |
|---|---|---|---|
| LCP | ≤ 2.5 с | > 4 с | отрисовка главного элемента |
| INP | ≤ 200 мс | > 500 мс | задержка ответа на взаимодействия (весь визит) |
| CLS | ≤ 0.1 | > 0.25 | сдвиги макета |
Оценка по 75-му перцентилю реальных пользователей (CrUX) [Ф: https://web.dev/articles/vitals]. Web Almanac 2025: все три метрики «хорошие» у 48% мобильных сайтов [И: https://almanac.httparchive.org/en/2025/performance].
- **Safari 26.2 (12.12.2025)** отдаёт `largest-contentful-paint` и `event` (Event Timing) → LCP и INP теперь измеримы и на iPhone; оба API — Baseline low [Ф: web-features].
- CrUX добавил экспериментальные метрики soft navigations для SPA [И].
- Lab: **Lighthouse 13** (13.6.0; 13.0 — 10.10.2025): аудиты переведены на «insights» как в DevTools Performance, требуется Node 22.19+ [Ф: https://github.com/GoogleChrome/lighthouse/releases].
- Field у себя: библиотека `web-vitals` (attribution build) → свой эндпоинт или Метрика (параметры визита).
```js
import { onLCP, onINP, onCLS } from 'web-vitals/attribution';
const send = (m) => navigator.sendBeacon('/rum', JSON.stringify({ n: m.name, v: m.value, id: m.id, a: m.attribution, url: location.pathname }));
onLCP(send); onINP(send); onCLS(send);
```

## 2. LCP: рецепт исправления
1. Найти LCP-элемент (DevTools → Performance → LCP; или `PerformanceObserver`).
2. TTFB ≤ 0.8 с: кеш HTML (CDN/nginx/композит), без редирект-цепочек.
3. LCP-картинка в HTML (не CSS-фон, не через JS), с приоритетом:
```html
<link rel="preload" as="image" href="/img/hero-1200.avif" imagesrcset="/img/hero-800.avif 800w, /img/hero-1200.avif 1200w" imagesizes="100vw" fetchpriority="high">
<img src="/img/hero-1200.avif" srcset="/img/hero-800.avif 800w, /img/hero-1200.avif 1200w" sizes="100vw"
     width="1200" height="675" alt="Диван «Милан» в интерьере" fetchpriority="high" decoding="async">
```
4. Не `loading="lazy"` на LCP; lazy — на всё ниже первого экрана.
5. Блокирующие CSS/JS: критический CSS инлайн (≤ 14 КБ), остальное `media`/`defer`/`type=module`.
6. Шрифт заголовка — preload woff2 своего хостинга.

## 3. INP: рецепт
- Найти: DevTools Performance (Interactions), LoAF (Long Animation Frames, Chromium) в RUM: `new PerformanceObserver(l => …).observe({ type: 'long-animation-frame', buffered: true })`.
- Чинить: дробить задачи (`scheduler.yield()` с фолбэком), убирать синхронный layout thrashing, откладывать аналитику (`requestIdleCallback`), уменьшать DOM (> 1 500 узлов — тревога), `content-visibility: auto` для длинных списков, debounce у фильтров, гидратация по видимости (острова).
- Сторонние скрипты (чаты, виджеты, пиксели) — главный источник плохого INP: грузить после взаимодействия или через фасад (кнопка-заглушка чата).

## 4. CLS: рецепт
- `width`/`height` или `aspect-ratio` у всех img/video/iframe/canvas.
- Резерв места под баннеры, cookie-плашку (снизу, `position: fixed`), рекламу.
- Шрифты: `font-display: swap` + метрики фолбэка (`size-adjust`, `ascent-override`) или `optional`.
- Не вставлять контент выше текущего (уведомления — поверх).
- Анимации — только transform/opacity.

## 5. Изображения
| Формат | Статус | Когда |
|---|---|---|
| AVIF | **Baseline high с 25.07.2026** | основной для фото |
| WebP | high | фолбэк |
| JPEG XL | Safari 17+, Chrome — возвращение в разработке ❓ | не основной |
| SVG | — | иконки, логотипы |
Генерация: `sharp` (Node), `squoosh-cli`, `avifenc`; в фреймворках — встроенные компоненты. `sizes="auto"` для lazy-картинок — Limited (Chromium). Качество AVIF 50–60 обычно визуально как JPEG 80.
```html
<picture>
  <source type="image/avif" srcset="/p/sofa-480.avif 480w, /p/sofa-960.avif 960w">
  <img src="/p/sofa-960.webp" srcset="/p/sofa-480.webp 480w, /p/sofa-960.webp 960w" sizes="(min-width: 900px) 33vw, 100vw"
       width="960" height="720" loading="lazy" decoding="async" alt="Диван «Милан», серый велюр">
</picture>
```

## 6. Шрифты
- Только свой хостинг (152-ФЗ: Google Fonts передаёт IP; плюс доступность). woff2, вариативный шрифт вместо 4–6 начертаний, подмножество `cyrillic,latin` (`pyftsubset` / glyphhanger).
```css
@font-face { font-family: 'Inter'; src: url('/fonts/Inter-var.woff2') format('woff2');
  font-weight: 100 900; font-display: swap; unicode-range: U+0000-00FF, U+0400-04FF, U+2116, U+20BD; }
```

## 7. Кеш и сжатие
- Статика с хешем в имени: `Cache-Control: public, max-age=31536000, immutable`.
- HTML: `no-cache` + ETag, или короткий `s-maxage` на CDN + `stale-while-revalidate`.
- Сжатие: brotli для текста; **zstd** — Baseline low с 11.02.2026 (`Content-Encoding: zstd`), nginx через модуль `zstd-nginx-module`, Caddy — встроенно ❓. Отдавать br/zstd по `Accept-Encoding`.
- HTTP/3 (QUIC) — на nginx 1.25+ / Caddy; 103 Early Hints — Chromium, полезно с CDN.
```nginx
location ~* \.(?:js|css|woff2|avif|webp|svg)$ { expires 1y; add_header Cache-Control "public, immutable"; }
brotli on; brotli_comp_level 5; brotli_static on;   # заранее сжатые .br из сборки
```

## 8. CDN в РФ (подробнее — ru-compliance-hosting)
Yandex Cloud CDN (от 150 ₽/мес ❓), Selectel CDN (от 500 ₽), NGENIX (от 6 900 ₽), EdgeCenter. Cloudflare — работает с перебоями/замедлениями у части провайдеров РФ [И], для российских сайтов не основной выбор.

## 9. Speculation rules и bfcache
- Speculation Rules API — **только Chromium** (Limited) — мгновенные переходы:
```html
<script type="speculationrules">
{ "prerender": [{ "where": { "and": [ { "href_matches": "/*" }, { "not": { "href_matches": ["/cart*", "/logout", "/*\\?*"] } } ] }, "eagerness": "moderate" }] }
</script>
```
Не пререндерить корзину, выход, страницы с побочными эффектами; аналитика должна учитывать `document.prerendering`.
- bfcache (мгновенный «назад»): не использовать `unload` (используй `pagehide`), не ставить `Cache-Control: no-store` на обычные страницы, закрывать WebSocket на `pagehide`. Проверка: DevTools → Application → Back/forward cache.

## 10. Структурированные данные (schema.org JSON-LD)
Базовый набор: `Organization`/`LocalBusiness` (NAP как на картах), `WebSite`, `BreadcrumbList`, `Product` + `Offer` (+ `AggregateRating` только при реальных отзывах на странице), `Article`, `FAQPage` (Google показывает FAQ-сниппеты только авторитетным гос/мед сайтам, но разметка полезна для ИИ [И]).
```html
<script type="application/ld+json">
{ "@context": "https://schema.org", "@type": "Product", "name": "Диван «Милан»", "sku": "MIL-3",
  "image": ["https://example.ru/p/sofa-960.avif"], "brand": { "@type": "Brand", "name": "Пример Мебель" },
  "offers": { "@type": "Offer", "price": "42900", "priceCurrency": "RUB",
    "availability": "https://schema.org/InStock", "url": "https://example.ru/catalog/milan/" } }
</script>
```
Проверка: Google Rich Results Test, Schema Markup Validator (validator.schema.org), Яндекс Вебмастер → «Валидатор микроразметки».

## 11. HTML для ИИ-ботов (GEO)
- **GPTBot, ClaudeBot, PerplexityBot, OAI-SearchBot не исполняют JS** — по логам Vercel/MERJ (12.2024) и свежим тестам 11.2026 (Datafalke, doesitcrawl); Googlebot и Applebot рендерят [И: https://vercel.com/blog/the-rise-of-the-ai-crawler].
- Значит: весь смысловой контент, цены, характеристики, FAQ, контакты, JSON-LD — в серверном HTML; таблицы — `<table>`, а не div-сетка; заголовки H1–H3 по смыслу; короткий ответ в начале раздела.
- robots.txt: решать с клиентом, каких ботов пускать (`User-agent: GPTBot` / `OAI-SearchBot` / `ClaudeBot` / `PerplexityBot` / `YandexAdditional`). Не блокировать «на всякий случай» — пропадёт видимость в ИИ-ответах.
- `llms.txt` — неофициальное предложение (llmstxt.org); крупные ИИ-поисковики его официально не используют [И]. Делать по желанию, дёшево.
- Проверка: `curl -s -A "Mozilla/5.0 (compatible; GPTBot/1.2; +https://openai.com/gptbot)" URL | sed 's/<[^>]*>//g' | grep -i "цена"`.

## 12. Яндекс
- Рендеринг JS: в Вебмастере настройка «Рендеринг страниц JavaScript» (бета: «Автоматически / Рендерить / Не рендерить»); при SSR рекомендуется «Не рендерить» [Ф: https://yandex.ru/support/webmaster/ru/yandex-indexing/rendering].
- Региональность, Яндекс Бизнес, турбо-страницы (закрыты в 2025 ❓) — не в зоне разработчика, кроме NAP в разметке.
- IndexNow (Яндекс, Bing) — пинг об изменениях URL: `https://yandex.com/indexnow?url=…&key=…` (ключевой файл в корне). Отправлять только после «да» владельца [правило бота].
- Clean-param в robots.txt для UTM и сортировок — Яндекс-специфично.

## 13. Миграция с 301 (кратко; полностью — skills-drafts/site-migration-301)
1. Выгрузить все URL старого сайта (sitemap + краулер + страницы с трафиком из Метрики/Вебмастера/GSC).
2. Таблица соответствия старый → новый 1:1 (не всё на главную).
3. 301 на сервере (nginx `map`), без цепочек; проверка скриптом.
```nginx
map $request_uri $new_uri { include /etc/nginx/redirects.map; }   # "/old-sofa.html /catalog/sofa/;"
server { if ($new_uri) { return 301 $new_uri; } }
```
```bash
while read old new; do code=$(curl -s -o /dev/null -w '%{http_code} %{redirect_url}' "https://example.ru$old"); echo "$old -> $code"; done < redirects.txt
```
4. Сохранить title/description/H1 и контент на ключевых страницах; обновить canonical, sitemap, внутренние ссылки.
5. После запуска: Вебмастер/GSC — переезд, мониторинг 404 и позиций 4–8 недель.

## 14. Проверки: Lighthouse 13 + Playwright
```bash
npx lighthouse@13 https://example.ru/ --preset=perf --form-factor=mobile --output=json --output-path=/tmp/lh.json --chrome-flags="--headless=new"
```
```ts
// tests/cwv.spec.ts (Playwright 1.65)
import { test, expect } from '@playwright/test';
test('LCP и CLS главной в лабе', async ({ page }) => {
  await page.goto('https://example.ru/', { waitUntil: 'load' });
  const m = await page.evaluate(() => new Promise<{ lcp: number; cls: number }>(res => {
    let lcp = 0, cls = 0;
    new PerformanceObserver(l => { for (const e of l.getEntries()) lcp = e.startTime; }).observe({ type: 'largest-contentful-paint', buffered: true });
    new PerformanceObserver(l => { for (const e of l.getEntries() as any) if (!e.hadRecentInput) cls += e.value; }).observe({ type: 'layout-shift', buffered: true });
    setTimeout(() => res({ lcp, cls }), 3000);
  }));
  expect(m.lcp).toBeLessThan(2500);
  expect(m.cls).toBeLessThan(0.1);
});
```
Лабораторные цифры ≠ полевые: финальная оценка — CrUX / RUM через 28 дней.

## Источники
- Web Vitals: https://web.dev/articles/vitals ; LCP: https://web.dev/articles/optimize-lcp ; INP: https://web.dev/articles/optimize-inp ; CLS: https://web.dev/articles/optimize-cls
- Lighthouse: https://github.com/GoogleChrome/lighthouse/releases
- Speculation rules: https://developer.chrome.com/docs/web-platform/prerender-pages ; bfcache: https://web.dev/articles/bfcache
- schema.org: https://schema.org/Product ; Google structured data: https://developers.google.com/search/docs/appearance/structured-data/intro-structured-data
- Яндекс JS-рендеринг: https://yandex.ru/support/webmaster/ru/yandex-indexing/rendering
- IndexNow: https://www.indexnow.org/
- ИИ-краулеры и JS: https://vercel.com/blog/the-rise-of-the-ai-crawler

## Чек-лист перед сдачей (скорость и поиск)
- [ ] Mobile Lighthouse 13 на главной, листинге, карточке, статье: Performance ≥ 90 или обосновано; LCP ≤ 2.5 с, CLS ≤ 0.1, TBT низкий.
- [ ] RUM (`web-vitals`) подключён или есть план проверки CrUX через 28 дней.
- [ ] LCP-картинка в HTML, `fetchpriority="high"`, без lazy; остальное lazy с размерами.
- [ ] AVIF/WebP, адаптивные `srcset/sizes`; шрифты woff2 self-host с кириллическим subset.
- [ ] Кеш-заголовки статики `immutable`; brotli (zstd — опционально); HTTP/2-3.
- [ ] Нет `unload`, страницы проходят bfcache; speculation rules не трогают корзину/выход.
- [ ] JSON-LD валиден (Rich Results / validator.schema.org / Вебмастер), данные совпадают с видимыми.
- [ ] `curl -A GPTBot` видит H1, цену/услугу, контакты, JSON-LD; robots.txt согласован с владельцем.
- [ ] 301 по таблице проверены скриптом: нет 404, нет цепочек; canonical и sitemap обновлены.
- [ ] Никаких пингов IndexNow/переобходов без «да» владельца.
