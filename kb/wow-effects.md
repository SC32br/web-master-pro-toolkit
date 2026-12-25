---
name: wow-effects
description: Use when adding animation, scroll effects, 3D, shaders, Lottie/Rive, particles, smooth scroll, magnetic cursor or kinetic typography to a site: ready recipes with code, bundle sizes measured on 30.11.2026, impact on LCP/INP/CLS, prefers-reduced-motion, mobile rules, and when to refuse an effect.
---
# Вау-эффекты: рецепты, вес, цена для CWV, когда отказаться

Срез 30.11.2026. Вес **замерен нами** (esbuild 0.28.2, `--bundle --minify --format=esm`, gzip -9 / brotli -q 11) на версиях из npm; это вес вашей сборки, а не «по статье». [Ф] официально, [И] исследование, [П] мнение.

## 0. Главный закон
1. Сначала CSS (0 КБ JS), потом лёгкая библиотека, потом тяжёлая.
2. Эффект не должен трогать LCP-элемент (H1/первое фото рисуются сразу, анимация — после).
3. Анимировать только `transform`, `opacity`, `filter` (по возможности), `clip-path`; не `top/left/width/height/margin`.
4. `prefers-reduced-motion: reduce` → движение выключено или заменено на fade.
5. Мобильный: 3D/шейдеры — упрощённая версия или постер; никаких курсорных эффектов на тач.
6. Бюджет JS на эффекты для обычного сайта — **≤ 50 КБ brotli**; для промо/имиджевого — до 300 КБ + ленивые ассеты, с явным согласием клиента.

## 1. Таблица веса (замер 30.11.2026)
| Что | Версия | min | gzip | brotli |
|---|---|---|---|---|
| CSS scroll-driven / View Transitions | — | 0 | 0 | 0 |
| motion/mini `animate` | motion 14.14.0 | 9.5 КБ | 3.6 | 3.3 |
| split-type | 0.3.4 | 11.7 | 4.5 | 4.1 |
| lenis | 1.3.29 | 21.4 | 6.1 | 5.5 |
| ogl (минимальная сцена) | 1.0.11 | 48 | 14.0 | 11.9 |
| dotlottie-web (JS) | 0.83.2 | 58 | 12.9 | 11.5 |
| └ + dotlottie-player.wasm | | | 480 | 376 |
| gsap core | 3.15.1 | 70.5 | 27.8 | 25.1 |
| gsap + ScrollTrigger | | 114.5 | 45.2 | 40.6 |
| gsap + ScrollTrigger + SplitText | | 122.1 | 48.4 | 43.3 |
| плагины GSAP отдельно (gzip): SplitText 3.7, ScrollSmoother 5.5, MorphSVG 9.5, Flip 9.7 | | | | |
| Motion `animate` (vanilla, полный) | 14.14.0 | 75.4 | 27.8 | 25.4 |
| Motion inView + scroll + animate | | 82.9 | 30.8 | 28.2 |
| tsparticles slim | 4.6.0 | 166 | 50.7 | 43.9 |
| lottie-web light | 5.13.0 | 168 | 47.8 | 41.6 |
| lottie-web full | 5.13.0 | 302 | 76.9 | 64.4 |
| rive canvas-lite (JS) | 2.55.1 | 227 | 63.9 | 55.7 |
| └ + rive.wasm | | | 364 | 288 |
| react + react-dom (для сравнения) | 19.3.1 | 217.5 | 67.3 | 57.9 |
| three — минимальная сцена (WebGL) | r187 | 526 | 131.4 | 108.5 |
| three — `import * as THREE` | r187 | 734 | 187.5 | 153.4 |
| three/webgpu — минимальная сцена | r187 | 803 | 220.6 | 178.6 |
| pixi.js | 8.23.0 | 532 | 153.9 | 126.8 |
| react + R3F + three | 9.8.2 | 1133 | 312 | 251 |
| @splinetool/runtime (JS) | 2.0.225 | 3991 | 1072 | 848 |
| └ + доп. wasm (hana-ui ~1096 gzip, physics ~570 gzip) | | | | |
Как перемерить — js-ts-runtime §8. Вес моделей/текстур/видео — отдельно и обычно больше кода.

## 2. Матрица «эффект → инструмент» [П]
| Эффект | Лучший выбор | Запасной |
|---|---|---|
| Появление блоков при скролле | CSS `animation-timeline: view()` | motion/mini + IntersectionObserver |
| Прогресс-бар чтения, параллакс фона | CSS `scroll()` | GSAP ScrollTrigger |
| Закреплённые секции (pin), скролл-сторителлинг | GSAP ScrollTrigger | — |
| Анимация переходов между страницами | View Transitions (same-doc / cross-doc) | Barba + GSAP (устар.) |
| Разбивка текста по буквам/словам | GSAP SplitText (бесплатен) | split-type |
| Морфинг SVG | GSAP MorphSVG | CSS `d: path()` (только Chromium/Firefox) |
| Перестановка карточек (фильтр каталога) | GSAP Flip / View Transitions | Motion layout (React) |
| Плавный скролл | Lenis (или ничего) | GSAP ScrollSmoother |
| Иконки/микроанимации от дизайнера | dotLottie (self-host wasm) | Rive для интерактивных |
| Интерактивный персонаж/кнопка со стейт-машиной | Rive | — |
| 3D-модель товара | `<model-viewer>`/three + glTF Draco/KTX2 | постер + видео |
| Фоновый шейдер (градиент, шум, жидкость) | ogl или голый WebGL2 | three |
| Частицы | Canvas 2D своими руками / OffscreenCanvas | tsparticles slim |
| Магнитный курсор, hover-эффекты | 20 строк JS + transform | — |
| 3D-сцена от дизайнера без кода | Spline (только промо, 850+ КБ) | экспорт в glTF → three |

---

## 3. Рецепты

### 3.1 Появление при скролле на чистом CSS (Baseline low 27.10.2026, Firefox 159)
```css
@media (prefers-reduced-motion: no-preference) {
  @supports (animation-timeline: view()) {
    .reveal {
      animation: reveal linear both;
      animation-duration: 1ms; /* Firefox: без ненулевой длительности не запускает */
      animation-timeline: view();
      animation-range: entry 0% cover 30%;
    }
  }
}
@keyframes reveal { from { opacity: 0; transform: translateY(40px) } to { opacity: 1; transform: none } }
```
Без поддержки — элемент просто виден (прогрессивное улучшение). CWV: 0 КБ, работает вне главного потока → INP не страдает. Не вешать на LCP-элемент.

Прогресс чтения:
```css
.progress { position: fixed; inset: 0 0 auto; height: 3px; background: var(--accent);
  transform-origin: 0 50%; animation: grow linear; animation-timeline: scroll(root); }
@keyframes grow { from { transform: scaleX(0) } to { transform: scaleX(1) } }
```

### 3.2 View Transitions
Между страницами многостраничного сайта (Chrome 126+, Safari 18.2+, Firefox 162 — с 08.12.2026 ❓):
```css
@view-transition { navigation: auto; }
.product-photo { view-transition-name: var(--vt-name); } /* задать уникально: style="--vt-name: p-123" */
::view-transition-old(root), ::view-transition-new(root) { animation-duration: .35s; }
@media (prefers-reduced-motion: reduce) { ::view-transition-group(*) { animation: none !important; } }
```
Внутри страницы (Baseline low 14.10.2025):
```js
function filterCatalog(apply) {
  if (!document.startViewTransition || matchMedia('(prefers-reduced-motion: reduce)').matches) return apply();
  document.startViewTransition(apply);
}
```
CWV: кросс-документные переходы задерживают отрисовку новой страницы на время анимации → держать ≤ 400 мс.

### 3.3 GSAP + ScrollTrigger (pin-сторителлинг)
Лицензия: с 30.04.2025 GSAP и **все** плагины бесплатны («Standard no-charge license»), но это не MIT: запрещено использовать в конкурирующих no-code конструкторах анимаций [Ф: https://gsap.com/licensing/].
```js
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
gsap.registerPlugin(ScrollTrigger);

const mm = gsap.matchMedia();
mm.add({ motion: '(prefers-reduced-motion: no-preference)', desktop: '(min-width: 900px)' }, (ctx) => {
  const { motion, desktop } = ctx.conditions;
  if (!motion) return;                              // reduced-motion: без анимаций
  const tl = gsap.timeline({
    scrollTrigger: { trigger: '.story', start: 'top top', end: '+=200%', scrub: 0.5, pin: desktop }
  });
  tl.from('.story__img', { scale: 1.2, opacity: 0 })
    .from('.story__text', { y: 60, opacity: 0, stagger: 0.15 }, '<0.2');
  return () => tl.kill();                           // очистка при смене брейкпоинта
});
```
Правила: `pin` создаёт отступ — резервировать место, иначе CLS; на мобильном pin часто отключать; не больше 3–5 ScrollTrigger-сцен на страницу; грузить GSAP через `import()` после LCP:
```js
new IntersectionObserver(async ([e], o) => { if (!e.isIntersecting) return; o.disconnect();
  (await import('./story.js')).init(); }, { rootMargin: '200px' }).observe(document.querySelector('.story'));
```

### 3.4 Кинетическая типографика (SplitText)
```js
import { gsap } from 'gsap'; import { SplitText } from 'gsap/SplitText';
gsap.registerPlugin(SplitText);
await document.fonts.ready;                             // иначе разобьёт до загрузки шрифта → прыжки
SplitText.create('.hero-title', {
  type: 'lines,words', mask: 'lines', autoSplit: true,  // перестраивается при ресайзе
  aria: 'auto',                                          // скринридер читает целую фразу
  onSplit: (self) => gsap.from(self.words, { yPercent: 110, stagger: 0.04, duration: 0.8, ease: 'expo.out' })
});
```
Не применять к H1, который является LCP, с `opacity: 0` на старте — LCP сдвинется на конец анимации. Решение: анимировать `transform`, начальное состояние видимое, или делать эффект на втором заголовке.

### 3.5 Flip — перестановка карточек при фильтрации
```js
import { Flip } from 'gsap/Flip'; gsap.registerPlugin(Flip);
const state = Flip.getState('.card');
applyFilter();                                   // меняем DOM
Flip.from(state, { duration: 0.5, ease: 'power2.inOut', absolute: true,
  onEnter: els => gsap.fromTo(els, { opacity: 0, scale: .9 }, { opacity: 1, scale: 1 }),
  onLeave: els => gsap.to(els, { opacity: 0, scale: .9 }) });
```

### 3.6 Motion (бывш. Framer Motion)
Ванильный мини-вариант (3.3 КБ br):
```js
import { animate } from 'motion/mini';
animate('.badge', { transform: ['scale(0.8)', 'scale(1)'], opacity: [0, 1] }, { duration: 0.4 });
```
React: `import { motion } from 'motion/react'` — `<motion.div layout initial={{opacity:0}} animate={{opacity:1}} />`; `useReducedMotion()` для отключения. Лицензия MIT.

### 3.7 Lenis — плавный скролл (и когда его не ставить)
```js
import Lenis from 'lenis';
import 'lenis/dist/lenis.css';
const lenis = new Lenis({ autoRaf: true, anchors: true }); // с 1.3.26 уважает prefers-reduced-motion
// связка с GSAP: lenis.on('scroll', ScrollTrigger.update); gsap.ticker.add(t => lenis.raf(t * 1000)); gsap.ticker.lagSmoothing(0)
```
Отказаться, если: сайт — магазин/каталог (раздражает, ломает «Найти на странице» и скролл в модалках), много нативных скролл-контейнеров, аудитория 45+. [П]

### 3.8 Three.js: 3D-модель товара/героя
```js
import { WebGLRenderer, Scene, PerspectiveCamera, AmbientLight, DirectionalLight } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';

const canvas = document.querySelector('canvas.sofa');
const renderer = new WebGLRenderer({ canvas, antialias: devicePixelRatio < 2, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));          // не 3x на телефонах
const scene = new Scene(), camera = new PerspectiveCamera(35, 1, 0.1, 100);
scene.add(new AmbientLight(0xffffff, 0.6), new DirectionalLight(0xffffff, 2));
const loader = new GLTFLoader()
  .setDRACOLoader(new DRACOLoader().setDecoderPath('/draco/'))   // self-host декодера
  .setKTX2Loader(new KTX2Loader().setTranscoderPath('/basis/').detectSupport(renderer));
const { scene: model } = await loader.loadAsync('/models/sofa.glb');
scene.add(model);
let visible = true;
new IntersectionObserver(([e]) => (visible = e.isIntersecting)).observe(canvas);
renderer.setAnimationLoop(() => { if (visible) renderer.render(scene, camera); }); // не рендерить вне экрана
```
- Модель: `gltf-transform optimize in.glb out.glb --compress draco --texture-compress ktx2` — цель ≤ 1–2 МБ.
- Постер (`<img>` AVIF) поверх canvas до загрузки → LCP — это постер, не 3D.
- Мобильный слабый (`navigator.hardwareConcurrency <= 4` или `deviceMemory <= 4`) → только постер/видео.
- Альтернатива без кода: `<model-viewer>` (Google, Apache-2.0) с AR.

### 3.9 WebGPU + TSL (three/webgpu)
```js
import * as THREE from 'three/webgpu';
import { color, positionLocal, sin, time, mix } from 'three/tsl';
const renderer = new THREE.WebGPURenderer({ antialias: true }); // сам откатится на WebGL2
await renderer.init();
const mat = new THREE.MeshStandardNodeMaterial();
mat.colorNode = mix(color('#1b1f3b'), color('#e94f37'), sin(positionLocal.y.add(time)).mul(0.5).add(0.5));
```
Статус: `WebGPURenderer` в three r187 всё ещё помечен экспериментальным; минимальная сцена ~179 КБ br против ~109 КБ у WebGL [замер]. Брать, когда нужны compute-шейдеры (сотни тысяч частиц), иначе WebGL.

### 3.10 Фоновый шейдер на ogl (12 КБ br)
```js
import { Renderer, Program, Mesh, Triangle } from 'ogl';
const renderer = new Renderer({ dpr: Math.min(devicePixelRatio, 1.5), alpha: true });
const gl = renderer.gl; document.querySelector('.hero-bg').append(gl.canvas);
const program = new Program(gl, {
  vertex: `attribute vec2 position; void main(){ gl_Position = vec4(position, 0., 1.); }`,
  fragment: `precision highp float; uniform float uTime; uniform vec2 uRes;
    void main(){ vec2 uv = gl_FragCoord.xy / uRes;
      float n = sin(uv.x*6. + uTime*.4) * cos(uv.y*5. - uTime*.3);
      gl_FragColor = vec4(mix(vec3(.08,.09,.2), vec3(.9,.3,.2), uv.y + n*.15), 1.); }`,
  uniforms: { uTime: { value: 0 }, uRes: { value: [innerWidth, innerHeight] } }
});
const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
function loop(t) { program.uniforms.uTime.value = t * 0.001; renderer.render({ scene: mesh }); if (!reduce) requestAnimationFrame(loop); }
renderer.setSize(innerWidth, innerHeight); requestAnimationFrame(loop);
```
Тот же фон в 0 КБ: CSS `@property --a` + анимированный `conic-gradient`/`radial-gradient` (html-css-modern §@property).

### 3.11 dotLottie (с self-host WASM!)
По умолчанию `@lottiefiles/dotlottie-web` скачивает `dotlottie-player.wasm` (~376 КБ br) с jsdelivr/unpkg → зарубежный CDN, IP посетителя за рубежом и риск недоступности. Обязательно:
```js
import { DotLottie } from '@lottiefiles/dotlottie-web';
DotLottie.setWasmUrl('/vendor/dotlottie-player.wasm');   // копия из node_modules
const anim = new DotLottie({ canvas: document.querySelector('#hero-lottie'), src: '/lottie/hero.lottie',
  autoplay: !matchMedia('(prefers-reduced-motion: reduce)').matches, loop: true });
```
Для 1–3 простых иконок дешевле SVG + CSS или lottie-web light (42 КБ br без WASM).

### 3.12 Rive (интерактив со стейт-машиной)
```js
import { Rive } from '@rive-app/canvas-lite';
const r = new Rive({ src: '/rive/button.riv', canvas: document.querySelector('#cta'), stateMachines: 'main',
  autoplay: true, onLoad: () => r.resizeDrawingSurfaceToCanvas() });
```
Вес: 56 КБ br JS + 288 КБ br WASM (тоже self-host: `RuntimeLoader.setWasmUrl('/vendor/rive.wasm')`). Оправдан для фирменного персонажа/сложной кнопки, не для иконок.

### 3.13 Spline
`@splinetool/runtime` — ~848 КБ br JS + WASM до ~1 МБ gzip; в npm нет поля license ❓ (условия на spline.design). Только для имиджевой промо-страницы, загрузка по клику «Показать 3D» и постер. Лучше: экспорт сцены в glTF → three.

### 3.14 Частицы на Canvas 2D + OffscreenCanvas
```js
// main.js
const canvas = document.querySelector('canvas.particles');
if (!matchMedia('(prefers-reduced-motion: reduce)').matches && 'transferControlToOffscreen' in canvas) {
  const off = canvas.transferControlToOffscreen();
  const w = new Worker(new URL('./particles.worker.js', import.meta.url), { type: 'module' });
  w.postMessage({ canvas: off, w: canvas.clientWidth, h: canvas.clientHeight, dpr: Math.min(devicePixelRatio, 2) }, [off]);
}
// particles.worker.js — рисование вне главного потока → INP не страдает
onmessage = ({ data: { canvas, w, h, dpr } }) => {
  canvas.width = w * dpr; canvas.height = h * dpr; const ctx = canvas.getContext('2d'); ctx.scale(dpr, dpr);
  const N = w < 600 ? 40 : 120;
  const p = Array.from({ length: N }, () => ({ x: Math.random()*w, y: Math.random()*h, vx: (Math.random()-.5)*.3, vy: (Math.random()-.5)*.3 }));
  (function frame() { ctx.clearRect(0,0,w,h); ctx.fillStyle = 'rgba(255,255,255,.6)';
    for (const q of p) { q.x = (q.x + q.vx + w) % w; q.y = (q.y + q.vy + h) % h; ctx.fillRect(q.x, q.y, 2, 2); }
    requestAnimationFrame(frame); })();
};
```
OffscreenCanvas — Baseline high. tsparticles slim (44 КБ br) — если нужны готовые пресеты.

### 3.15 Магнитная кнопка / кастомный курсор
```js
if (matchMedia('(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)').matches) {
  document.querySelectorAll('[data-magnetic]').forEach(el => {
    el.addEventListener('pointermove', e => {
      const r = el.getBoundingClientRect();
      const x = (e.clientX - r.left - r.width / 2) * 0.25, y = (e.clientY - r.top - r.height / 2) * 0.25;
      el.style.transform = `translate(${x}px, ${y}px)`;
    });
    el.addEventListener('pointerleave', () => { el.style.transform = ''; });
  });
}
```
```css
[data-magnetic] { transition: transform .3s cubic-bezier(.2,.8,.2,1); will-change: transform; }
```
Кастомный курсор: не скрывать системный (`cursor: none`) на формах и ссылках; всегда оставлять видимый фокус клавиатуры.

### 3.16 Параллакс
CSS: `animation-timeline: view()` + `translateY` на фоне (см. 3.1). Глубина ≤ 20%, на мобильном выключить. Старый трюк `background-attachment: fixed` — не работает на iOS и дорог по отрисовке.

---

## 4. Влияние на CWV и как не сломать
| Риск | Причина | Защита |
|---|---|---|
| LCP ↑ | H1/фото стартуют с `opacity:0`; тяжёлый JS в `<head>`; 3D вместо картинки | LCP-элемент видим сразу; эффекты через `import()` после `load`; постер |
| INP ↑ | scroll/pointer обработчики, рендер на главном потоке, гидратация большого React-дерева | CSS-таймлайны, `passive: true`, OffscreenCanvas, `scheduler.yield()` |
| CLS ↑ | pin без места, загрузка шрифта после SplitText, вставка canvas без размеров, баннеры | `aspect-ratio`, резерв высоты, `document.fonts.ready`, `font-display: optional/swap` + `size-adjust` |
| Батарея/нагрев | бесконечный rAF вне экрана | IntersectionObserver + `visibilitychange` → пауза |
| Доступность | автодвижение > 5 с без паузы (WCAG 2.2.2), вспышки > 3/с (2.3.1) | кнопка паузы, reduced-motion |

## 5. Когда отказаться (говорить клиенту прямо) [П]
- Интернет-магазин/каталог: никакого smooth scroll, pin-сторителлинга в карточке, 3D-фона на листинге. Деньги приносят скорость и фильтр.
- Аудитория на слабых Android и мобильном интернете (регионы) — 3D и Spline только по клику.
- Эффект ради эффекта: если без него смысл страницы не теряется и он стоит > 30 КБ — убрать.
- Нет постера/фолбэка, нет reduced-motion — не сдавать.
- Spline/R3F на лендинге услуг: 250–850+ КБ ради «крутилки» → замена видео (AV1/H.264, ≤ 1.5 МБ, `poster`, `preload="none"`).
- Звук: только по явному действию пользователя, с кнопкой выключения.

## Источники
- GSAP docs/лицензия: https://gsap.com/docs/v3/ , https://gsap.com/licensing/
- Scroll-driven animations: https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_scroll-driven_animations
- View Transitions: https://developer.chrome.com/docs/web-platform/view-transitions
- Motion: https://motion.dev/docs ; Lenis: https://github.com/darkroomengineering/lenis
- three.js: https://threejs.org/docs/ ; WebGPURenderer/TSL: https://threejs.org/docs/#api/en/renderers/webgpu/WebGPURenderer ❓
- ogl: https://github.com/oframe/ogl ; model-viewer: https://modelviewer.dev/
- dotLottie web: https://developers.lottiefiles.com/docs/dotlottie-player/dotlottie-web/ ; Rive: https://rive.app/docs/runtimes/web/web-js
- glTF-Transform: https://gltf-transform.dev/

## Чек-лист перед сдачей (эффекты)
- [ ] Вес каждого эффекта перемерен (таблица §1 или свой замер) и вписан в бюджет; итог JS эффектов ≤ 50 КБ br (обычный сайт).
- [ ] LCP-элемент не анимируется из невидимого состояния; LCP ≤ 2.5 с на мобильном профиле.
- [ ] INP ≤ 200 мс при скролле/наведении/клике; нет rAF вне экрана.
- [ ] CLS ≤ 0.1: у canvas/видео/lottie есть размеры, pin не сдвигает контент, шрифты загружены до SplitText.
- [ ] `prefers-reduced-motion: reduce` проверен (DevTools → Rendering): движение выключено или заменено fade.
- [ ] Мобильный: курсорные эффекты отключены, 3D заменено постером/видео на слабых устройствах.
- [ ] WASM/декодеры (dotLottie, Rive, Draco, Basis) и библиотеки — self-host, без зарубежных CDN.
- [ ] Лицензии: GSAP Standard (не для no-code конструкторов), Spline — условия сайта; остальное MIT/Apache.
- [ ] Автодвижение > 5 с имеет паузу; нет вспышек > 3 раз/с.
- [ ] Без JS страница читаема и полна (эффекты — прогрессивное улучшение).
