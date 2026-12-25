# Watch Dash — Geometry Dash for Redmi Watch 5 / 6

Порт Geometry Dash для часов **Redmi Watch 5** и **Redmi Watch 6** (**Xiaomi Vela OS / QuickApp**, экран **432×514**, `designWidth: 432`, сборщик `aiot-toolkit@1.1.4`).

## Готовый пакет

- `dist/com.watchdash.gd.debug.1.0.0.rpk` (подписан встроенной debug-подписью `aiot-toolkit` для sideloading на часы / эмулятор).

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
- Шипы: соседние одинаковые шипы склеиваются в один широкий спрайт до 16 клеток (`spike_*_c.png`), а плотные связки (чередование full/mini, разные типы рядом) предрендерятся в один combo-спрайт (`scombo_<level>_<id>.png`). Один ряд шипов = одно `<image>` вместо 4–8 альфа-слоёв.
- Горизонтальный + вертикальный 2D-chunking платформ (`786` блоков Stereo Madness → `199` `<div>`, `661` deco → `34` `<div>`, `423` pit-шипов → `20` полос).
- Сохранение FPS, скина, рекордов Normal/Practice % и монет в `@system.storage`.
