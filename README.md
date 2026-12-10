# SciAudit Student

Учебный проект по проверке научных утверждений. На одном наборе из минимум 18 утверждений сравниваем ручную разметку, однопроходную LLM и Python-агента. Агент ищет доказательства по всему доступному тексту статьи, выносит вердикт и перепроверяет его отдельным шагом.

## Статьи команды

| № в каталоге | ID в проекте | Статья |
|---|---|---|
| 16 | `P016` | [CAR-bench: Evaluating the Consistency and Limit-Awareness of LLM Agents under Real-World Uncertainty](https://aclanthology.org/2026.acl-long.1886/) |
| 62 | `P062` | [Are Large Language Models Ready for Multi-Turn Tabular Data Analysis?](https://proceedings.mlr.press/v267/li25aj.html) |
| 68 | `P068` | [HawkBench: Investigating Resilience of RAG Methods on Stratified Information-Seeking Tasks](https://proceedings.neurips.cc/paper_files/paper/2025/hash/59fe60482e2e5faf557c37d121994663-Abstract-Datasets_and_Benchmarks_Track.html) |

Предлагаемый план эксперимента использует № 16 и № 62 для настройки и № 68 для контрольной оценки после фиксации модели, промптов и алгоритма.

## Как загрузить свою разметку

| Статья | Ветка для работы | Утверждения и ручная разметка | Полный текст статьи |
|---|---|---|---|
| № 16 | `annotations/p016` | [`data/annotations/P016/`](data/annotations/P016/) | `data/papers/P016.json` |
| № 62 | `annotations/p062` | [`data/annotations/P062/`](data/annotations/P062/) | `data/papers/P062.json` |
| № 68 | `annotations/p068` | [`data/annotations/P068/`](data/annotations/P068/) | `data/papers/P068.json` |

1. Клонируйте репозиторий или выполните `git pull` на локальной `main`. Создайте свою ветку из таблицы.
2. Установите зависимости и запустите [конвертер PDF](scripts/pdf_to_json.py) из корня репозитория. В примере для № 16 замените путь, название и ID на данные своей статьи.

   ```bash
   python -m pip install -r requirements.txt
   python scripts/pdf_to_json.py "путь/к/статье.pdf" --paper-id P016 --title "CAR-bench: Evaluating the Consistency and Limit-Awareness of LLM Agents under Real-World Uncertainty" --output data/papers/P016.json
   ```

   Сверьте черновой JSON с оригиналом, особенно ключевые таблицы, подписи и порядок блоков. Если текст нельзя распространять, оставьте JSON локально и приложите к PR ссылку и инструкцию для его воспроизведения.

3. Откройте скачанный файл [`tools/sciaudit-annotation.html`](tools/sciaudit-annotation.html) в браузере. Загрузите JSON статьи и введите логин GitHub. Для каждого из минимум шести утверждений укажите место исходной формулировки, самостоятельно отметьте доказательные блоки, выберите вердикт, напишите обоснование и запишите фактическое время. Выполните ручную разметку до запуска LLM.
4. Скачайте из формы `inputs.jsonl` и `manual.jsonl` и положите оба файла в папку своей статьи из таблицы. Форма присваивает одинаковый `instance_id` обеим записям. Проверьте данные из корня репозитория, затем откройте pull request в `main`. В выводе для готовой статьи количество утверждений и ручных записей должно совпадать.

   ```bash
   python scripts/collect_manual.py --paper P016
   ```

После объединения PR соберите общие файлы на актуальной `main`. Команда проверит схемы, уникальность ID, соответствие утверждений ручным записям и ссылки на блоки. Она заново запишет только `data/submission/inputs.jsonl` и `data/submission/manual.jsonl`. Любые правки вносите в папки статей, чтобы они сохранились при следующей сборке.

```bash
python scripts/collect_manual.py --write
```

## Данные и код

- `data/papers/` хранит полные структурированные тексты. Каждый абзац, таблица или подпись имеет стабильный `bid`. При ограничениях на распространение используем ссылку и воспроизводимый способ подготовки текста.
- `data/submission/` содержит метаданные, входы, ручную разметку, сырые и исправленные ответы, независимые проверки и согласованные метки. Идентификатор утверждения, например `P016_C01`, одинаков во всех записях об этом утверждении. На вход подаются утверждение и путь к полной статье.
- `data/robustness/` хранит отдельный эксперимент с перефразированием утверждений и изменением форматирования статей при сохранении смысла.
- `src/` содержит модули двух методов, `schemas/` задаёт форматы данных, `scripts/` содержит конвертер, команды проверки, сборки и расчёта метрик.
- `tools/` содержит локальную форму ручной разметки.
- `reports/` содержит общий отчёт и описание вклада участников.

В репозитории есть инструменты подготовки и разметки статей, схемы, baseline и синтетические примеры форматов в `data/examples/`.

## Qwen3-14B в JupyterLab

Откройте [`notebooks/qwen3_14b.ipynb`](notebooks/qwen3_14b.ipynb) из клона репозитория в GPU-ядре с CUDA-версией PyTorch. Запустите ячейки сверху вниз. Ноутбук проверит GPU, установит зависимости из `requirements-qwen.txt`, загрузит зафиксированную ревизию модели в 4-битном формате и проверит один ответ по схеме проекта.

При загрузке bitsandbytes квантует исходные веса. Для первого скачивания нужно около 30 ГБ, поэтому используйте постоянный каталог кэша с запасом места. Модель работает на GPU с контекстом до 8192 токенов по умолчанию. В этот лимит входят промпт и запас на ответ. Скачивание весов и запуск происходят в окружении JupyterLab.

Baseline и агент могут переиспользовать `Qwen3Local.generate(messages)` из `src/local_llm.py`. Создавайте экземпляр модели один раз на прогон. Для сравнения зафиксируйте ту же ревизию, настройки генерации и бюджет контекста в обоих режимах.

## Запуск baseline

В GPU-окружении с CUDA-версией PyTorch выполните из корня репозитория:

```bash
python -m pip install -r requirements-qwen.txt
python scripts/collect_manual.py --write
python run.py --method baseline --input data/submission/inputs.jsonl --output outputs/llm_raw.jsonl
```

Для проверки на синтетическом примере укажите `--input data/examples/inputs.jsonl`. Baseline загружает Qwen один раз и делает один вызов на утверждение. В промпт попадает утверждение и статья. Если полная статья превышает бюджет, программа ранжирует блоки по совпадениям слов с утверждением, повышает вес редких слов и берёт блоки до лимита. Блоки передаются в исходном порядке статьи. Бюджет можно задать флагами `--context-tokens` и `--max-new-tokens`.

В `llm_raw.jsonl` сохраняются JSON-объекты модели в одну строку без переоценки вердиктов или правки ссылок. Журнал `logs/baseline.jsonl` содержит настройки, переданные `bid`, исходный текст каждой генерации и ошибки. Путь журнала можно задать через `--log`. При ответе с ошибкой формата или ссылок программа сохраняет исходный текст в журнал, продолжает прогон без повторного вызова и завершает его с кодом 1. В файле предсказаний остаются прошедшие проверку ответы. Для повторного прогона с сохранением прежних результатов задайте другие пути вывода и журнала.

## Команды для следующих этапов

```bash
python -m pip install -r requirements.txt
python run.py --method agent --input data/submission/inputs.jsonl --output data/submission/agent_raw.jsonl
python scripts/validate.py --kind input --path data/submission/inputs.jsonl
python scripts/check_submission.py --data-dir data/submission
python scripts/score.py --gold data/submission/final_annotations.jsonl --pred data/submission/agent_raw.jsonl
```

Структура и JSON-схемы взяты из [шаблона задания](https://github.com/mcpushka/project-repo/tree/314a311).
