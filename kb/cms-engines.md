---
name: cms-engines
description: Use when working on a site built on 1C-Bitrix, WordPress, Tilda or a headless CMS (Payload, Strapi, Directus, Sanity), or choosing one: Bitrix D7/components/composite/1C exchange/speed-up, WordPress 7 blocks/FSE/Interactivity API/headless, Tilda limits and export, headless CMS licences and availability in Russia.
---
# Движки и CMS 2026: Битрикс, WordPress, Tilda, headless

Срез 30.11.2026. [Ф] официально, [И] исследование, [П] мнение. Общее правило: **сначала чинить на текущем движке, переписывать — только по decision-matrix.md**.

## 0. Карта выбора [П]
| Ситуация | Решение |
|---|---|
| Интернет-магазин с 1С (остатки, цены, заказы), РФ | **1С-Битрикс** (Малый бизнес/Бизнес) — чинить и ускорять; витрину можно частично вынести на Astro |
| Контентный сайт, блог, услуги | WordPress 7 (block theme) или Astro + headless |
| Быстрый лендинг без разработчика | Tilda (Zero Block); тяжёлые эффекты — через HTML-блок |
| Каталог/контент для нескольких фронтов, команда JS | Payload 3 (MIT) или Strapi 5 (MIT) на своём VPS в РФ |
| Webflow, Framer | **не предлагать для РФ**: официальные ограничения по санкциям (Webflow help — обновл. 28.05.2025; Framer — 15.09.2026) [Ф] |

---

## 1. 1С-Битрикс (Управление сайтом)
### Версии и требования
- Модуль `main` 26.1100.0 (09.10.2026) [Ф: https://dev.1c-bitrix.ru/docs/versions.php?module=main].
- С 01.02.2026 обновления требуют **PHP ≥ 8.2**, рекомендуется 8.4; MySQL 8.0+/MariaDB 10.6+ или PostgreSQL (поддерживается в новых редакциях) ❓ [Ф: новости 1С-Битрикс].
- Документация переехала: **https://docs.1c-bitrix.ru/** (старый dev.1c-bitrix.ru/api_help — архив).
- Окружение: «1С-Битрикс: Веб-окружение» (BitrixVM/BitrixEnv) — nginx + Apache/php-fpm, push-сервер, memcached/redis.

### Структура проекта (правильно)
```
/local/                      ← всё своё — только здесь (обновления не трогают)
  templates/main/            ← шаблон сайта: header.php, footer.php, styles, dist/ (Vite)
  components/vendor/name/    ← свои компоненты
  templates/main/components/bitrix/catalog.section/.default/  ← кастомные шаблоны штатных компонентов
  php_interface/init.php     ← обработчики событий, автозагрузка
  modules/vendor.module/     ← свой модуль (D7, lib/, install/)
/bitrix/                     ← ядро, НЕ править
```
Грех №1 в аудитах: правки в `/bitrix/templates` и `/bitrix/components` — слетают при обновлении.

### D7 ORM: выборки с кешем
```php
use Bitrix\Main\Loader;
use Bitrix\Iblock\Elements\ElementCatalogTable; // API-код инфоблока = catalog
Loader::includeModule('iblock');
$items = ElementCatalogTable::getList([
    'select' => ['ID', 'NAME', 'CODE', 'PREVIEW_PICTURE', 'PRICE_' => 'PRICE'], // ❓ поле цены зависит от настроек
    'filter' => ['=ACTIVE' => 'Y', '=IBLOCK_SECTION_ID' => $sectionId],
    'order'  => ['SORT' => 'ASC'],
    'limit'  => 24,
    'cache'  => ['ttl' => 3600, 'cache_joins' => true], // кеш ORM-запроса
])->fetchAll();
// сброс: ElementCatalogTable::cleanCache();
```
Документация ORM-кеша: раздел «ORM → Кеширование выборок» на https://docs.1c-bitrix.ru/ (сайт отдаёт 403 ботам, открывать в браузере).

### Кеш компонентов и тегированный кеш
```php
// в class.php своего компонента
if ($this->startResultCache($this->arParams['CACHE_TIME'], [$sectionId, $USER->GetGroups()])) {
    $taggedCache = \Bitrix\Main\Application::getInstance()->getTaggedCache();
    $taggedCache->registerTag('iblock_id_' . $iblockId);  // сбросится при изменении инфоблока
    $this->arResult['ITEMS'] = $items;
    $this->includeComponentTemplate();
}
```

### Композитный сайт
- Страница отдаётся из HTML-кеша, динамические зоны (корзина, имя пользователя) догружаются AJAX. Включение: Настройки → Композитный сайт [Ф: https://docs.1c-bitrix.ru/pages/performance/composite-site.html].
- В компоненте динамическая зона:
```php
$frame = $this->createFrame()->begin('<span class="cart-count">…</span>'); // заглушка
echo $arResult['COUNT'];
$frame->end();
```
- Ловушки: персональные цены и капча ломают композит; заглушки должны иметь те же размеры (иначе CLS).

### Обмен с 1С (CommerceML 2)
- Точка: `/bitrix/admin/1c_exchange.php`, шаги `type=catalog&mode=checkauth → init → file → import`; компонент `bitrix:catalog.import.1c` [Ф].
- Хуки: `OnBeforeCatalogImport1C`, `OnSuccessCatalogImport1C` (пересчёт, сброс кеша, вебхук на внешнюю витрину).
- Для больших каталогов: пошаговый импорт (`INTERVAL`), выгрузка только изменений, обмен ночью, отключение поискового индекса на время импорта.

### Ускорение Битрикса (по приоритету) [П, по опыту аудитов]
1. PHP 8.3/8.4 + OPcache (`opcache.memory_consumption=256`, `validate_timestamps=0` в проде).
2. Кеш: memcached/redis в `.settings.php` (`cache` → `type`), включить автокеширование компонентов, тегированный кеш.
3. Композит для анонимов.
4. Монитор производительности (`/bitrix/admin/perfmon_panel.php`) → медленные компоненты и SQL; индексы на свойствах фильтра; фасетный индекс инфоблока для умного фильтра.
5. Отключить неиспользуемые модули и агентов на хитах (агенты — на cron: `BX_CRONTAB_SUPPORT`).
6. Фронт: свой шаблон без jQuery-плагинов «на всякий случай»; Vite-сборка в `/local/templates/main/dist` (manifest.json → подключение через `\Bitrix\Main\Page\Asset`); объединение/минификация штатно — только если нет своей сборки.
7. Изображения: `CFile::ResizeImageGet` + WebP/AVIF (штатная конвертация в новых версиях ❓ или nginx), `loading="lazy"` кроме первой картинки, `width/height`.
8. HTTP: HTTP/2-3, brotli, `Cache-Control` для `/upload/` и `/local/templates/*/dist/`.
9. SEO-модуль: ЧПУ, `canonical`, sitemap штатным генератором по расписанию; убрать дубли `?PAGEN_1=`, `?sort=` (canonical/robots).

### Headless-Битрикс (частичный перенос витрины)
- REST (`/rest/`, вебхуки) или свой контроллер D7 (`\Bitrix\Main\Engine\Controller`) → JSON для Astro/Next; корзина и оформление остаются на Битриксе. Стоимость ×2–4 к ремонту (decision-matrix.md).

---

## 2. WordPress 7
### Версии
- **WordPress 7.0 «Armstrong»** — 20.05.2026; **7.1 «Mary Lou»** — 19.08.2026; текущая 7.1.5 [Ф: https://wordpress.org/news/ , https://api.wordpress.org/core/version-check/1.7/]. Gutenberg-плагин — 24.5.
- 7.1: клиентская обработка медиа (сжатие/ресайз в браузере через Wasm), редактор всегда в iframe (старые блоки без apiVersion 3 — проверить), SVG Icon API, Abilities API (описание возможностей сайта для ИИ/MCP) ❓ детали сверить в Field Guide [Ф: https://make.wordpress.org/core/].
- Требования: PHP 8.x (рекомендуется 8.3+), MySQL 8 / MariaDB 10.6+.

### Block theme (FSE) — современный способ
```
my-theme/
  style.css           ← заголовок темы
  theme.json          ← токены: цвета, шрифты (self-host), отступы, layout
  templates/index.html, single.html, page.html, archive-product.html
  parts/header.html, footer.html
  patterns/hero.php
```
```json
{ "$schema": "https://schemas.wp.org/trunk/theme.json", "version": 3,
  "settings": {
    "appearanceTools": true,
    "layout": { "contentSize": "720px", "wideSize": "1200px" },
    "typography": { "fluid": true, "fontFamilies": [{ "slug": "body", "name": "Inter",
      "fontFamily": "Inter, sans-serif",
      "fontFace": [{ "fontFamily": "Inter", "fontWeight": "100 900", "src": ["file:./assets/fonts/Inter.woff2"] }] }] } } }
```
### Свои блоки и Interactivity API
```bash
npx @wordpress/create-block@latest price-calc --variant dynamic
```
Interactivity API — штатная лёгкая реактивность для фронта блоков (директивы `data-wp-*`, без React на фронте):
```php
<div data-wp-interactive="mebel/calc" <?php echo wp_interactivity_data_wp_context(['qty' => 1, 'price' => 42900]); ?>>
  <button data-wp-on--click="actions.inc">+</button>
  <output data-wp-text="state.total"></output>
</div>
```
```js
import { store, getContext } from '@wordpress/interactivity';
store('mebel/calc', {
  state: { get total() { const c = getContext(); return (c.qty * c.price).toLocaleString('ru-RU') + ' ₽'; } },
  actions: { inc() { getContext().qty++; } }
});
```
### Ускорение WP
- Убрать «комбайны» (page builders Elementor/Divi на новом сайте не брать; на старом — оценить перенос на блоки).
- Объектный кеш (Redis), страничный кеш (nginx fastcgi_cache или плагин), OPcache.
- Плагины: каждый — проверка веса (Query Monitor), отказ от тех, что грузят JS на всех страницах.
- Медиа: WP 7.1 сжимает на клиенте; плюс AVIF (поддержка с WP 6.5), `fetchpriority="high"` на LCP (ядро ставит само с 6.3).
### Headless WordPress
- REST API `/wp-json/wp/v2/` или WPGraphQL → Astro/Next. Плюс: редакторы остаются в привычной админке. Минус: превью, формы и плагины перестают «просто работать».
- Безопасность: обновления ядра/плагинов автоматически, xmlrpc выключить, 2FA для админов, `DISALLOW_FILE_EDIT`.

---

## 3. Tilda
- Zero Block: абсолютное позиционирование по брейкпоинтам, пошаговые анимации и триггеры по скроллу; в 2026 — импорт в Zero Block из HTML и через расширение Chrome, ИИ-генерация и Vibe-блоки ❓ [И: tilda.cc/ru/answers].
- Тариф Business — 1 000 ₽/мес при оплате за год, 5 сайтов, экспорт статического HTML [Ф: https://tilda.cc/ru/pricing/].
- Ограничения для разработчика: много своего JS → блок T123 (HTML); общий CSS/JS Tilda тяжёлый; LCP часто плохой из-за lazy-load всех картинок и шрифтов.
- Ускорение: меньше блоков на странице, собственные шрифты (woff2), отключить ненужные эффекты, изображения ≤ 200 КБ, проверка мобильной версии Zero Block на каждом брейкпоинте.
- Выход из Tilda: экспорт HTML (Business) → перенос на Astro (контент руками/скриптом); 301 по старым URL.
- 152-ФЗ: формы Tilda — данные проходят через сервера Tilda (РФ) ❓; приём во внешние сервисы (Google Sheets) — нельзя (23-ФЗ).

---

## 4. Headless CMS
| CMS | Версия | Лицензия | Хостинг в РФ | Когда |
|---|---|---|---|---|
| **Payload 3** | 3.94.2 | MIT; с 06.2025 принадлежит Figma, остаётся open source [Ф: https://www.figma.com/blog/payload-joins-figma/] | свой VPS, Postgres/Mongo/SQLite | встраивается в Next.js-приложение; TS-конфиг коллекций |
| **Strapi 5** | 5.64.0 | Community — MIT; EE платная | свой VPS | классическая headless с админкой, REST/GraphQL |
| **Directus 12** | 12.7.0 | BSL-подобная «Monospace Sustainable Core»: бесплатно при выручке < $5 млн и < 50 сотрудников ❓ [Ф: directus.io/license] | свой VPS | админка поверх существующей SQL-БД |
| Sanity | SaaS | проприетарный SaaS (облако за рубежом) | данные за рубежом → 23-ФЗ риск, если есть ПДн; явной блокировки РФ не нашли ❓ | только для контента без ПДн |
| Contentful, Storyblok | SaaS | — | зарубежное облако, оплата из РФ затруднена | не предлагать |

Payload — коллекция товаров:
```ts
import type { CollectionConfig } from 'payload';
export const Products: CollectionConfig = {
  slug: 'products',
  admin: { useAsTitle: 'name' },
  access: { read: () => true },
  fields: [
    { name: 'name', type: 'text', required: true },
    { name: 'slug', type: 'text', unique: true, index: true },
    { name: 'price', type: 'number', min: 0 },
    { name: 'photos', type: 'upload', relationTo: 'media', hasMany: true },
  ],
  hooks: { afterChange: [({ doc }) => fetch(`${process.env.SITE}/api/revalidate?tag=product:${doc.slug}`)] },
};
```
Strapi 5: `npx create-strapi@latest`, Document Service API (`strapi.documents('api::product.product').findMany()`), i18n и draft/publish встроены.

---

## 5. Хостинг под движки в РФ (кратко; подробнее — ru-compliance-hosting)
- Битрикс: VPS с BitrixVM или специализированные тарифы (Timeweb, REG.RU, Beget, Selectel) — PHP 8.2+.
- WordPress: любой PHP-хостинг; для скорости — VPS + nginx + Redis.
- Headless/Node: VPS (Selectel, Timeweb Cloud, Yandex Cloud Compute, VK Cloud), Docker, Postgres; бэкапы БД ежедневно, хранение в РФ.

## Источники
- Битрикс docs: https://docs.1c-bitrix.ru/ ; версии модулей: https://dev.1c-bitrix.ru/docs/versions.php
- WordPress: https://wordpress.org/news/ ; Interactivity API: https://developer.wordpress.org/block-editor/reference-guides/interactivity-api/
- theme.json: https://developer.wordpress.org/themes/global-settings-and-styles/
- Tilda: https://tilda.cc/ru/pricing/
- Payload: https://payloadcms.com/docs ; Strapi: https://docs.strapi.io/ ; Directus: https://directus.io/docs
- Webflow РФ: https://help.webflow.com/hc/en-us/articles/33961211010323 ; Framer: https://www.framer.com/help/articles/restricted-countries/

## Чек-лист перед сдачей (CMS)
- [ ] Свой код только в `/local` (Битрикс) / дочерней или своей теме и плагине (WP); ядро не тронуто.
- [ ] Резервная копия БД и файлов до изменений + проверенный план отката.
- [ ] Кеш включён (компонентный/тегированный/композит или страничный+объектный); после изменения контента кеш сбрасывается.
- [ ] Обмен с 1С проверен на копии: товары, цены, остатки, заказы туда и обратно.
- [ ] PHP ≥ 8.2, OPcache включён; обновления ядра применены.
- [ ] Нет лишних плагинов/модулей, грузящих JS/CSS на всех страницах.
- [ ] Формы: согласие на ПДн, данные не уходят в зарубежные сервисы.
- [ ] Шрифты и скрипты не с зарубежных CDN.
- [ ] SEO: ЧПУ, canonical, sitemap, 301 со старых URL, нет дублей с параметрами.
- [ ] Админка: 2FA/сильные пароли, лишние пользователи удалены, вход в админку не индексируется.
