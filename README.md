# web-master-pro-toolkit

Переиспользуемые утилиты и справочники для бота «Веб-мастер Pro»: пакетная подготовка медиа для веба, матрица выбора «починить / частично / переписать» и база знаний по вёрстке, стеку, CMS, производительности, эффектам и требованиям для сайтов в России.

## Структура

```
web-master-pro-toolkit/
├── tools/
│   ├── clean_media.py        чистка метаданных, конвертация в WebP/AVIF, сжатие видео, постеры, SEO-имена файлов
│   └── test_clean_media.py   офлайн-тесты утилиты
├── kb/
│   ├── cms-engines.md        1С-Битрикс, WordPress, Tilda, headless CMS
│   ├── design-trends-2026.md направления веб-дизайна 2026
│   ├── frameworks.md         Astro, Next.js, Nuxt, SvelteKit и другие фреймворки
│   ├── html-css-modern.md    семантическая вёрстка, WCAG 2.2, современный CSS
│   ├── js-ts-runtime.md      JavaScript, TypeScript и инструменты сборки
│   ├── perf-seo-geo-dev.md   Core Web Vitals, картинки, шрифты, кеш, разметка для поиска
│   ├── ru-compliance-hosting.md  152-ФЗ, cookie, формы, оплата, хостинг в РФ
│   └── wow-effects.md        анимация, 3D, шейдеры, Lottie/Rive и их бюджет
├── decision-matrix.md        когда чинить сайт, когда переделывать частично, когда переписывать
├── LICENSE
└── README.md
```

## Требования

- Python 3.10 или новее.
- Pillow для обработки изображений (`pip install pillow`).
- ffmpeg и ffprobe для видео, GIF и постеров (системный пакет, например `apt install ffmpeg`).
- AVIF доступен, если Pillow собран с поддержкой libavif.
- pytest (опционально) для тестов.

Справочники `kb/` и `decision-matrix.md` читаются как текст, зависимостей у них нет.

## Примеры запуска

```bash
python3 tools/clean_media.py ./photos --out ./photos-clean
python3 tools/clean_media.py ./img.png --out ./out --format webp --max-width 1600
python3 tools/clean_media.py "./Фото с Мастером.jpg" --out ./out --slug
python3 tools/clean_media.py ./clip.mp4 --out ./out --reencode --max-width 1280 --poster --poster-time 1.5
python3 tools/clean_media.py ./anim.gif --out ./out --gif-mp4
python3 tools/clean_media.py ./media --out ./out --dry-run
```

Исходные файлы утилита не перезаписывает, результат всегда пишется в папку `--out`.

Тесты:

```bash
python3 -m pytest -q tools/test_clean_media.py
```

## Лицензия

MIT, см. `LICENSE`.
