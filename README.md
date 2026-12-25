# Watch Dash — Geometry Dash for Redmi Watch 5 / 6

Порт Geometry Dash для часов **Redmi Watch 5** и **Redmi Watch 6** (**Xiaomi Vela OS / QuickApp**, экран **432×514**, `designWidth: 432`, сборщик `aiot-toolkit@1.1.4`).

## Готовый пакет

- `dist/com.watchdash.gd.debug.5.1.0.rpk` (подписан встроенной debug-подписью `aiot-toolkit` для sideloading на часы / эмулятор).

## Быстрая замена уровня `.gmd` и пересборка

1. Положите ваш `.gmd` (или `.txt`) файл в папку `levels_raw/` (например `levels_raw/stereo_madness.gmd` или `levels_raw/my_level.gmd`).
2. Запустите одну команду:

```bash
# Автоматически подхватит levels_raw/stereo_madness.gmd (или первый .gmd/.txt в levels_raw/)
# Порядок: import (считает combo-спрайты шипов) -> assets (рисует PNG) -> validate -> build -> verify
npm run rebuild

# Либо явно укажите свой файл:
node tools/import-gmd.js levels_raw/my_level.gmd --name "My Level" && npm run validate && npm run build && npm run verify
```

## Свои спрайты

При желании положите свои PNG в `assets_raw/` (`cube_classic.png`, `spike.png`, `ship.png`, `coin.png`, `logo.png`, `icon.png`) и выполните:

```bash
npm run assets && npm run validate && npm run build && npm run verify
```

## Особенности архитектуры (без лагов на LVGL)

- Никакого `<canvas>`, `setInterval`, `transform: rotate(...)` и полноэкранных `opacity`-слоёв.
- Заранее сгенерированные PNG-кадры куба (5 скинов × 12 углов с шагом 30°) и кораблика (5 углов наклона).
- Игровой цикл строго на `setTimeout` (следующий кадр планируется только после завершения текущего).
- Физика независима от FPS (фиксированный внутренний шаг `1/60s` с аккумулятором `dt`): работает одинаково на `10 / 15 / 20 / 25 / 30` FPS.
- Жёсткий object pooling + dirty-checking + sliding-window culling по отсортированному `X`.
- Вся статичная геометрия уровня (блоки, deco, ямы, шипы, порталы) запекается в **непрозрачные плитки** (`tile_<level>_<zone>_<id>.png`) по цветовым зонам: в кадре двигаются только 3–10 маленьких картинок вместо ~45 виджетов.
- Плитки нарезаются по пустым строкам (разрыв ≥ 24 px) и ограничены 120 КБ декодированного RGBA — это убирает провалы FPS и перезагрузки часов в плотных секциях (в v5.0.1 плитка в конце Stereo Madness была 150×450 = 263 КБ и часы перезагружались на ~86%).
- Шипы, ямы, combo-спрайты и порталы больше не входят в `.rpk`: они генерируются только как исходники для запекания (`build/bake_tmp`).
- Сетка фона рисуется под плитками (как в оригинале), HUD — полоса прогресса с голубой заливкой, меню/выбор уровня/иконки/настройки — в стиле GD 1.0 (синий фон с сеткой, розовая стрелка «назад», значки сложностей, ряд FPS 5–30).
- Сохранение FPS, скина, рекордов Normal/Practice % и монет в `@system.storage`.
