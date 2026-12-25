---
name: ru-compliance-hosting
description: Use when building or changing a site for Russia: 152-FZ personal data (consent rules since 01.09.2025, localization since 01.07.2025, fines since 30.05.2025, RKN notifications, cross-border transfer), 406-FZ login restrictions, the Russian-language rule from 01.03.2026, hosting and CDN in Russia, YooKassa/SBP payments and 54-FZ receipts, Yandex SmartCaptcha, Metrica vs Google Analytics. Technical checklist, not legal advice.
---
# Сайт для России: закон, хостинг, платежи (срез 30.11.2026)

**Не юридическая консультация.** Это технический чек-лист разработчика со ссылками на нормы; спорные вопросы — юристу клиента. Подробный аудит 152-ФЗ — скилл `pdn-152fz-check`. [Ф] официально/текст закона, [И] вторичный источник, [П] мнение.

## 1. Персональные данные (152-ФЗ) — что должен сделать код

### 1.1 Локализация (ч. 5 ст. 18 152-ФЗ, в ред. 23-ФЗ)
- С **01.07.2025** запрещено собирать ПДн граждан РФ с использованием баз данных за рубежом — сбор, запись, хранение должны идти в РФ [Ф: http://www.consultant.ru/document/cons_doc_LAW_61801/].
- Для разработчика: формы, заявки, регистрации, корзина → сервер/БД в РФ. Нельзя: Google Forms, Typeform, HubSpot-формы, Airtable, Firebase, Sanity с ПДн, отправка заявок напрямую на Gmail. РКН в 11.2026 публично указывал на Google Forms ❓ [И].
- Хранилище файлов (резюме, фото для замера) — S3 в РФ (Yandex Object Storage, Selectel, VK Cloud).

### 1.2 Согласие (ст. 9) — с 01.09.2025 отдельный документ
- Согласие на обработку ПДн должно быть **отдельным** от других документов (не внутри политики/оферты), конкретным, предметным, информированным, сознательным, однозначным [Ф: ч. 1 ст. 9 в ред. 156-ФЗ от 24.06.2025].
- В вёрстке:
```html
<form method="post" action="/api/lead">
  <input name="name" autocomplete="name" required>
  <input name="phone" type="tel" autocomplete="tel" required>
  <label><input type="checkbox" name="pd_consent" value="v2026-09" required>
    Даю <a href="/consent-pd/" target="_blank">согласие на обработку персональных данных</a></label>
  <label><input type="checkbox" name="ads_consent" value="v2026-09">
    Согласен получать рекламные рассылки</label>   <!-- отдельный, необязательный -->
  <p class="note">Подробнее — в <a href="/privacy/">Политике обработки персональных данных</a>.</p>
  <button>Отправить</button>
</form>
```
- Галочка **не проставлена заранее**; рекламное согласие (ст. 18 38-ФЗ «О рекламе») — отдельно и необязательно.
- Сервер хранит: дату-время, IP, версию текста согласия, какие галочки — доказательство согласия.
```sql
CREATE TABLE consents (id bigserial PRIMARY KEY, lead_id bigint, kind text, text_version text, ip inet, ua text, created_at timestamptz DEFAULT now());
```

### 1.3 Политика (ч. 2 ст. 18.1)
- Опубликовать политику обработки ПДн на сайте, ссылка из подвала и у каждой формы. Реквизиты оператора, цели, перечень данных, сроки, права субъекта, порядок отзыва.

### 1.4 Уведомления в РКН
- Уведомление о начале обработки (ст. 22) — до начала обработки; изменения — в течение 10 рабочих дней [Ф].
- Трансграничная передача (ст. 12, с 01.03.2023) — отдельное уведомление **до** начала. Срабатывает, если на сайте зарубежные сервисы, получающие ПДн/идентификаторы: Google Analytics, GTM с зарубежными пикселями, Meta Pixel, зарубежные чаты, reCAPTCHA, шрифты/скрипты с зарубежных CDN (IP) [И].
- Портал: https://pd.rkn.gov.ru/

### 1.5 Cookie
- Прямого «cookie-закона» в РФ нет, но идентификаторы аналитики могут считаться ПДн → практика: плашка с информированием + ссылка на политику, а для рекламных/зарубежных трекеров — согласие до загрузки [П].
```js
if (localStorage.getItem('cookie_ok') === 'all') loadMetrika(); // загружаем аналитику только после согласия, если так решил клиент
```

### 1.6 Штрафы (КоАП ст. 13.11 в ред. 420-ФЗ, с 30.05.2025) [Ф: http://www.consultant.ru/document/cons_doc_LAW_34661/]
| Нарушение | Юрлица |
|---|---|
| Обработка без согласия / с нарушением требований к согласию | 300–700 тыс. ₽ (повторно до 1.5 млн) ❓ |
| Не подано уведомление в РКН | 100–300 тыс. ₽ |
| Не уведомили об утечке | 1–3 млн ₽ |
| Утечка ПДн (13.11 ч. 12+) | 3–15 млн ₽ по числу субъектов; повторно — оборотный штраф 1–3% выручки (до 500 млн) |
Не обещать клиенту «штрафов не будет» — только снижение риска.

## 2. 406-ФЗ: авторизация на сайтах
- С 01.12.2023 российские сайты должны авторизовывать пользователей из РФ одним из способов: номер телефона РФ, Госуслуги (ЕСИА), ЕБС, или иная российская ИС, владелец которой — гражданин/юрлицо РФ (VK ID, Яндекс ID, Сбер ID и т. п.) [Ф: ст. 10 149-ФЗ в ред. 406-ФЗ].
- «Войти через Google/Apple/Facebook» и вход по одному e-mail **не соответствуют**. Штрафы введены с 07.07.2026, до 700 тыс. ₽ для юрлиц ❓ [И: Гарант].
- Для разработчика: e-mail-вход оставить только вместе с привязкой RU-телефона (SMS/звонок) или VK ID/Яндекс ID.

## 3. Русский язык на сайте (с 01.03.2026)
- Поправки (закон о защите русского языка; Закон о защите прав потребителей) — информация для потребителей, в том числе интерфейс сайта: кнопки, меню, формы, вывески — на русском; иностранный текст допускается дублем, равным по оформлению; исключения — товарные знаки и фирменные наименования [И: КонсультантПлюс/Гарант, обзоры 2025–2026] ❓ уточнять у юриста.
- В коде: `lang="ru"`, кнопки «Купить», не «Buy»; английские слоганы — с русским переводом рядом.

## 4. Хостинг в РФ
| Тип | Провайдеры (примеры) | Для чего |
|---|---|---|
| VPS/облако | Selectel, Timeweb Cloud, Yandex Cloud, VK Cloud, REG.RU Cloud, Beget VPS | Node/SSR, Битрикс VM, БД |
| Shared PHP | Beget, Timeweb, REG.RU, SprintHost | WordPress, небольшой Битрикс |
| Managed БД | Yandex Managed PostgreSQL, Selectel DBaaS | ПДн в РФ, бэкапы |
| Object Storage | Yandex Object Storage, Selectel S3, VK Cloud S3 | медиа, бэкапы |
Требования: дата-центр в РФ (локализация), бэкапы ежедневно (хранение в РФ), TLS (Let’s Encrypt работает; сертификаты российского УЦ НУЦ Минцифры — опционально, браузеры кроме Яндекс Браузера их не доверяют) [И].
Аттестация ИСПДн / 152-ФЗ-хостинг (УЗ-3/УЗ-4) — у Selectel, Yandex Cloud, VK Cloud есть сертифицированные сегменты — для мед/фин данных.

## 5. CDN в РФ
| CDN | Цена от | Заметки |
|---|---|---|
| Yandex Cloud CDN | ~150 ₽/мес ❓ (поминутно/по трафику) | на базе EdgeCDN; интеграция с Object Storage |
| Selectel CDN | ~500 ₽/мес | — |
| NGENIX | от 6 900 ₽/мес | крупные медиа/ритейл, защита от DDoS |
| EdgeCenter | по трафику | — |
Зарубежные CDN (Cloudflare, Fastly, jsdelivr, unpkg, Google Fonts) — нестабильны из РФ и передают IP за рубеж → не использовать для критичных ресурсов.

## 6. Платежи: ЮKassa, СБП, 54-ФЗ
- ЮKassa API v3: `POST https://api.yookassa.ru/v3/payments`, Basic Auth (shopId:secretKey), обязательный заголовок `Idempotence-Key` [Ф: https://yookassa.ru/developers/api].
```ts
// server only! секретный ключ — из env, не в клиенте
const r = await fetch('https://api.yookassa.ru/v3/payments', {
  method: 'POST',
  headers: { 'Authorization': 'Basic ' + btoa(`${process.env.YK_SHOP}:${process.env.YK_SECRET}`),
             'Idempotence-Key': crypto.randomUUID(), 'Content-Type': 'application/json' },
  body: JSON.stringify({
    amount: { value: '42900.00', currency: 'RUB' }, capture: true,
    confirmation: { type: 'embedded' },              // виджет на своей странице; или redirect
    description: `Заказ №${orderId}`, metadata: { orderId },
    receipt: { customer: { email }, items: [{ description: 'Диван «Милан»', quantity: '1.00',
      amount: { value: '42900.00', currency: 'RUB' }, vat_code: 1, payment_mode: 'full_payment', payment_subject: 'commodity' }] }
  })
});
const { confirmation } = await r.json(); // confirmation.confirmation_token → виджет
```
- Виджет: `https://yookassa.ru/checkout-widget/v1/checkout-widget.js`, `new window.YooMoneyCheckoutWidget({ confirmation_token, return_url }).render('payment-form')`.
- Статус — только по вебхуку `payment.succeeded` (проверять IP-диапазоны ЮKassa или перезапрашивать платёж по API), не по return_url.
- СБП — способ `sbp` (если подключён в договоре).
- 54-ФЗ: онлайн-чек обязателен при оплате на сайте — через «Чеки от ЮKassa» или свою онлайн-кассу (АТОЛ Онлайн, OFD). Объект `receipt` в платеже.
- Альтернативы: CloudPayments, Тинькофф (Т-Касса), Robokassa, Сбер Эквайринг.

## 7. Капча: Yandex SmartCaptcha
- Бесплатно 10 000 успешных проверок/мес, далее ~109.8 ₽ за 1 000 (до 100 тыс.), ~76.86 ₽ за 1 000 сверх ❓ [Ф: https://yandex.cloud/ru/docs/smartcaptcha/pricing].
- reCAPTCHA/hCaptcha — зарубежные (трансграничная передача) → заменить.
```html
<script src="https://smartcaptcha.yandexcloud.net/captcha.js" defer></script>
<div class="smart-captcha" data-sitekey="ключ_клиента" data-invisible="true"></div>
```
Сервер: `GET https://smartcaptcha.yandexcloud.net/validate?secret=…&token=…&ip=…` → `status: "ok"`. Секрет — только на сервере.
Альтернатива без сервиса: honeypot-поле + time-trap + rate limit в nginx.

## 8. Аналитика: Метрика vs GA
| | Яндекс Метрика | Google Analytics 4 |
|---|---|---|
| Данные | в РФ | за рубежом → уведомление о трансграничной передаче |
| Вебвизор | есть (маскировать поля форм!) | нет |
| Доступность из РФ | стабильна | нестабильна, реклама Google в РФ не работает |
Рекомендация [П]: Метрика (с `webvisor: true` только при маскировании ПДн — `ym-hide-content`/`ym-disable-keys`) и Вебмастер; GA — только если клиент осознанно хочет и подаёт уведомление.
```html
<input name="phone" class="ym-disable-keys">  <!-- не записывать ввод в Вебвизор -->
```
Загрузка Метрики — после `load`/согласия, `defer`, чтобы не бить по INP.

## 9. Прочее для РФ
- Реклама на сайте и маркировка (ERID) — для баннеров партнёров, 347-ФЗ ❓.
- Реквизиты продавца (ст. 9 ЗоЗПП; правила дистанционной торговли): наименование, ОГРН, адрес — в подвале/«Контактах».
- Возрастная маркировка (436-ФЗ) — для информационной продукции, на коммерческих сайтах обычно не требуется ❓.
- Доступность: ГОСТ Р 52872-2019 (для госсайтов обязателен), для коммерции — WCAG 2.2 AA как ориентир.

## Источники
- 152-ФЗ: http://www.consultant.ru/document/cons_doc_LAW_61801/
- КоАП ст. 13.11: http://www.consultant.ru/document/cons_doc_LAW_34661/
- Портал ПДн РКН: https://pd.rkn.gov.ru/ (из-за рубежа часто не открывается)
- 149-ФЗ (ст. 10, 406-ФЗ): http://www.consultant.ru/document/cons_doc_LAW_61798/
- ЮKassa API: https://yookassa.ru/developers/api ; виджет: https://yookassa.ru/developers/payment-acceptance/integration-scenarios/widget/basics
- SmartCaptcha: https://yandex.cloud/ru/docs/smartcaptcha/
- Метрика (Вебвизор, маскирование): https://yandex.ru/support/metrica/

## Чек-лист перед сдачей (РФ)
- [ ] Все формы пишут в БД/почту на серверах в РФ; нет Google Forms/Typeform/зарубежных CRM-форм.
- [ ] У каждой формы: неотмеченная галочка согласия со ссылкой на **отдельный** текст согласия; рекламное — отдельно и необязательно; на сервере хранится дата, IP, версия.
- [ ] Политика ПДн опубликована, ссылка в подвале и у форм; реквизиты продавца на сайте.
- [ ] Нет зарубежных скриптов/шрифтов/CDN без решения клиента (иначе — уведомление о трансграничной передаче).
- [ ] Вход: RU-телефон / VK ID / Яндекс ID / Госуслуги, а не только Google/Apple/e-mail.
- [ ] Интерфейс на русском (кнопки, меню, формы); иностранное — дублем.
- [ ] Хостинг и бэкапы в РФ; TLS; секреты (ЮKassa, капча) только в env на сервере.
- [ ] Оплата: Idempotence-Key, статус по вебхуку, чек 54-ФЗ в платеже, тест в тестовом магазине.
- [ ] Капча — SmartCaptcha или honeypot, не reCAPTCHA.
- [ ] Метрика: поля с ПДн замаскированы в Вебвизоре, скрипт загружается отложенно.
- [ ] В отчёте клиенту — пометка «не юридическая консультация» и что передать юристу.
