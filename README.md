# Эффект домино кризисной повестки

Репозиторий сопровождает статью «Эффект домино кризисной повестки. Структура и динамика межуровневого распространения информационных сигналов о региональной проблематике в Telegram». Здесь собраны исходные коды, промпты, реестры каналов, подготовленные таблицы событий и сюжетов, а также численные результаты оценивания. Пояснения к методическим решениям приведены в приложении H статьи.

## Структура

```
data_collection/           сбор публикаций через Telegram API
  windows_export/          выгрузка сырых файлов и векторов для внешнего пользователя
registries/                реестры каналов. Федеральные, региональные медиа, органы власти
markup/                    детектор упоминания региона, построение потока F
events/                    разметка отдельных новостных событий через DeepSeek-V3
stories/                   сборка событий в кризисные сюжеты
prompts/                   промпты ROZ и SAME
data_prepared/             события, сюжеты, связи и четырехпотоковая панель
analysis/                  оценивание модели и проверки устойчивости
  01_fit_main.py           основная модель на полной выборке
  02_fit_matched.py        модель на подвыборке с региональным стартом
  03_robustness.py         чувствительность к ширине ядра и порогу объединения
  04_placebo.py            перестановочные тесты и обращение времени
  05_bootstrap_BC.py       бутстрэп по целым сюжетам
  06_profiles.py           региональная типология на основе силуэта и Ward
  07_calendar_shift.py     сдвиг календарного окна для диагностики F
  08_bc_bootstrap.py       BC-коррекция бутстрэп-интервалов
validation/                независимая валидация оценок
tables/                    численные результаты, использованные в приложениях A—G
figures/                   графики лесных диаграмм, годовых сравнений и типологии
```

## Воспроизведение

Полная цепочка от сбора публикаций до оценивания повторяется следующими командами.

```bash
python data_collection/telegram_api_collector.py \
    --registry registries/federal_channels.csv \
    --date-from 2024-04-05 --date-to 2024-04-10 \
    --out data/federal_messages/2024-04/

python markup/build_F_stream.py \
    --federal-dir data/federal_messages/ \
    --patterns markup/region_patterns.json \
    --out data_prepared/F_stream.parquet

python events/01_sample.py
python events/02_verify.py
bash   stories/run_sujety.sh

python analysis/01_fit_main.py        data_prepared/pre_stories_reclass_post.pkl
python analysis/05_bootstrap_BC.py    data_prepared/pre_stories_reclass_post.pkl
python analysis/08_bc_bootstrap.py    tables/boot_full.json tables/groups.json results/bc_intervals.csv
python analysis/03_robustness.py
python analysis/04_placebo.py
python analysis/07_calendar_shift.py
```

## Данные в репозитории

В папке `data_prepared/` размещены таблицы `events.csv`, `stories.csv` и `links.csv`, ограниченные выборкой, вошедшей в анализ. Там же лежит четырехпотоковая панель `pre_stories_reclass_post.pkl`, подаваемая напрямую в `analysis/01_fit_main.py`. Числовые результаты оценивания, использованные при построении приложений A—G, хранятся в папке `tables/`.

## Доступ к сырым публикациям и векторам

Полная база Telegram-сообщений 2022—2026 годов содержит 14 463 канала и около 68 миллионов записей. Она в репозиторий не выкладывается. Вместо этого подготовлена ограниченная выгрузка. В нее входят сырые публикации и векторные представления только тех событий и сюжетов, что вошли в опубликованный анализ. Общий вес выгрузки около 55 ГБ для сырых файлов и около 22 ГБ для векторов. Соответствие между файлами и использованными идентификаторами сюжетов перечислено в `MANIFEST.json` на стороне сервера.

Выгрузка обслуживается HTTP-сервером на Windows-машине автора. Адрес и токен доступа публикуются в разделе Releases этого репозитория, поэтому отдельное обращение к автору не требуется.

Скачивание выполняется клиентским скриптом из этого же репозитория.

```bash
python data_collection/windows_export/client_fetch.py \
    --url   <URL из релизных заметок> \
    --token <TOKEN из релизных заметок> \
    --out   ./data_release
```

Клиентский скрипт читает `MANIFEST.json` и забирает перечисленные в нем файлы. Проверено, что сервер ограничен папкой релиза и отдает только файлы разрешенных форматов, а защита от выхода за ее пределы встроена в код.

## Настройка сервера. Справочно для автора

На Windows-машине установлены переменные окружения для сборки релизного подмножества. Первый шаг собирает каталог `C:\petlya\release`, в который попадают только нужные `.jsonl.gz` и `.npz`.

```bat
set PETLYA_RAW_ROOT=D:\tg_analysis\raw
set PETLYA_VECTORS_ROOT=D:\tg_analysis\vectors
set PETLYA_STORIES_CSV=C:\petlya\data_prepared\stories.csv
set PETLYA_RELEASE_OUT=C:\petlya\release
python data_collection\windows_export\build_release_subset.py
```

Запуск сервера оформлен в `run_server.bat`. Перед первым запуском в этом файле заменяется значение `PETLYA_ACCESS_TOKEN`, и порт 8443 открывается в брандмауэре Windows.

## Используемые модели

Для построения векторных представлений сообщений применялась многоязычная модель `multilingual-e5-base`. Для разметки событий и сборки сюжетов использовалась большая языковая модель `deepseek-chat` (DeepSeek-V3) с промптами из `prompts/prompts.txt`.

Токены и ключи в коде репозитория не содержатся. Требуются переменные окружения `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`, `TELEGRAM_SESSION_NAME` для сбора данных и `DEEPSEEK_API_KEY` для вызовов модели.

## Лицензия

Исходный код распространяется на условиях MIT. Метаданные Telegram-каналов и подготовленные таблицы распространяются на условиях CC BY-NC 4.0 с обязательной ссылкой на статью.
