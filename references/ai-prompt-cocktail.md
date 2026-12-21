# Промты для ИИ-видео: коктейль эспрессо-мартини

Сохранено 2026-12-21. Здесь только тексты промтов и план, без ключей, имён и ссылок. Платный запуск только по согласованию с владельцем: сначала цена и `--dry-run` (AGENTS п.7), в промте только то, что просили, плюс негативный (AGENTS п.6).

## 1. Рекламный ролик с раскадровкой (адаптация промта про тирамису)

10 с, 16:9, по раскадровке из кадров. Для рилса заменить 16:9 на 9:16. 20 кадров за 10 с — слишком много (0,5 с на кадр): оставить 8-10 ключевых кадров или разбить на 2-3 клипа по 5 с. Нужна модель с картинками-референсами. ИИ всегда 720P.

```
Create a 10-second, 16:9 ultra-photorealistic luxury cocktail commercial following all storyboard frames in exact chronological order. Maintain a matte-black bar top, absolute black background, elegant hands in black nitrile gloves, warm directional studio lighting and premium beverage aesthetics. Show ice falling into a steel shaker, measured pours of vodka, coffee liqueur and fresh espresso, a hard shake with condensation on the metal, straining a velvety espresso martini through a fine strainer into a chilled coupe glass, a thick creamy foam forming on top, placing three coffee beans on the foam, and wiping a drop from the rim. Finish with a slow cinematic push-in on the finished cocktail with glistening foam and condensation on the glass. Combine stabilized first-person POV, extreme macro shots, 45° close-ups and precise overhead compositions, with three controlled speed ramps during the ice drop, the espresso pour and the strain into the glass. Use realistic liquid and ice physics, seamless visual continuity, luxury Italian jazz house music at 120 BPM and synchronized bar ASMR (ice, shaker, pour). No faces, extra hands, distorted anatomy, inconsistent ingredients or glassware, camera shake, text, logos, narration or vocals.
```

## 2. Оживление фото бармена (рилс 9:16, два клипа по 5 с)

Исходник: фото бармена с шейкером (1536×1024), для рилса обрезано до 9:16 (`crop=576:1024:480:0`, затем 720×1280), первый кадр `projects/mart/first_frame.jpg` (не в git). Wan 2.7 i2v (`scripts/ai_video.py i2v ... --image кадр.jpg --dur 5 --res 720P --ratio 9:16 --dry-run`) или HappyWan (нужен workspace ID Alibaba).

Клип 1, первый кадр — фото. Начало работы:
```
The bartender in the photo starts working: he shakes the steel shaker with confident rhythmic motion, smiling at the camera, then opens it and pours the espresso martini through a strainer into a chilled coupe glass on the bar. Keep the same room, the same people in the background, the same lighting and the same face. Stable camera, natural motion, realistic liquid physics.
```
Клип 2, первый кадр — последний кадр клипа 1. Подача:
```
The bartender places the finished espresso martini with a creamy foam and three coffee beans on the bar and slides it toward the camera, then hands it to a guest with a friendly smile. Keep the same room, the same lighting and the same face. Stable camera, natural motion, realistic liquid physics.
```
Негативный промт (общий для обоих):
```
distorted face, changed face, extra fingers, extra hands, deformed anatomy, extra people, text, logo, watermark, flicker, camera shake, glow, light leaks, blur, new objects
```

## Стоимость (оценка на 2026-12-21, не сверена до цента)
- HappyWan 720P ≈ $0,10/с (Prime ≈ $0,14/с), Wan 2.7 i2v 720P $0,10/с. Два клипа по 5 с ≈ $1,0-1,4, с одним перегенерированием вдвое больше.
- Проба 3 с на 480P ≈ $0,15 (по сторонним данным).
- Эндпоинт HappyWan: `https://{WorkspaceId}.ap-southeast-1.maas.aliyuncs.com/...`, не `dashscope-intl`.

## Риски
- Лицо может «плыть»: если проба плохая, снять реальный кадр подачи, ИИ оставить для фона.
- Музыку лучше накладывать отдельно (актуальные треки из библиотеки Instagram при ручной публикации).

## Результат пробы (2026-12-21, Wan 2.7 i2v 720P, 2 клипа по 5 с, ≈ $1,00)
- Клип 1 (фото → шейкер → переливание): лицо и комната сохранились. Модель сама сменила общий план на крупный (склейка), это не из промта.
- Клип 2 (от последнего кадра клипа 1): со 2-й секунды появилось другое лицо (волосы, щетина, полка за спиной). Взяты только первые 3,1 с, где лица в кадре нет. Подача получилась лишь как «рука берёт бокал».
- На повтор: в промте клипа 2 указать «face stays out of frame, camera on hands and glass» и негатив «face visible». Стоимость ещё ≈ $0,50.
- Итог в одну склейку: логотип + клип 1 + начало клипа 2 + финальная заставка, 13,7 с, без музыки.

## Итоговая сборка (2026-12-21)
Артур снял ролик приготовления сам (горизонтальный 640×360, 10 с). ИИ оживил только два фото в 9:16 (Wan 2.7 i2v 720P, 3 с, ≈ $0,30 каждое, `--no-extend`):
- Клип 1 (фото: бармен у стола с ингредиентами): «The bartender in the photo smiles at the camera and gestures invitingly with his gloved hand toward the bar, inviting the viewer to watch the cocktail being prepared. Keep the same face, the same room, the same bottles and tools, the same lighting. Stable camera, natural motion.»
- Клип 2 (фото: бармен с коктейлем): «The bartender in the photo smiles and extends the finished espresso martini toward the camera, handing the cocktail over to the viewer. Keep the same face, the same glass with the foam and three coffee beans, the same room and lighting. Stable camera, natural motion.»
- Негатив: distorted face, changed face, extra fingers, extra hands, deformed anatomy, extra people, text, logo, watermark, flicker, camera shake, glow, light leaks, scene cut, new objects.
- Лицо при i2v с готового фото в 9:16 сохранилось (в отличие от клипа 2 пробы с обрезанного кадра). Горизонтальный ролик вставлен «fit» на чёрном фоне. Сборка: две версии, с заставками (21,2 с) и без (15,5 с).
- Всего на ИИ по этой теме потрачено около $2,60 (проба $1,00, неудачная 10-секундная генерация $1,00, оживление фото $0,60).
