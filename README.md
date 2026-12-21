# Эффект домино кризисной повестки

Репозиторий сопровождает статью «Эффект домино кризисной повестки. Структура и динамика межуровневого распространения информационных сигналов о региональной проблематике в Telegram». Здесь собраны исходные коды, промпты, реестры каналов, подготовленные таблицы событий и сюжетов, а также численные результаты оценивания. Пояснения к методическим решениям приведены в приложении H статьи.

## Издание с дополненными приложениями

[Статья, код и указатель файлов](publication/README.md) · [Рисунки](publication/figures) · [Таблицы](publication/tables) · [Сверка расчётов](publication/CHECKS.md)

Для восстановления публикационных таблиц и рисунков запустите `python publication/code/rebuild.py`. Ниже описаны прежние этапы обработки. Исходные каталоги figures и tables сохранены для совместимости.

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

## Используемые модели

Для построения векторных представлений сообщений применялась многоязычная модель `multilingual-e5-base`. Для разметки событий и сборки сюжетов использовалась большая языковая модель `deepseek-chat` (DeepSeek-V3) с промптами из `prompts/prompts.txt`.

Токены и ключи в коде репозитория не содержатся. Требуются переменные окружения `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`, `TELEGRAM_SESSION_NAME` для сбора данных и `DEEPSEEK_API_KEY` для вызовов модели.

## Лицензия

Исходный код распространяется на условиях MIT. Метаданные Telegram-каналов и подготовленные таблицы распространяются на условиях CC BY-NC 4.0 с обязательной ссылкой на статью.
