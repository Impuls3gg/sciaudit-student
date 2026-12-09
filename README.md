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

1. Создайте ветку от актуальной `main`. Подготовьте полный структурированный текст статьи по [схеме статьи](schemas/paper.schema.json). Если текст нельзя распространять, подготовьте JSON локально и приложите к PR ссылку, инструкцию и скрипт для его воспроизведения.
2. Заполните `inputs.jsonl` в папке своей статьи. Добавьте минимум шесть реальных утверждений, по одному JSON-объекту на строку. Укажите точное место исходной формулировки в `claim.source_location` и относительный путь к полному тексту в `article_path`. Используйте ID с префиксом своей статьи, например `P016_C01`. [Синтетический пример входа](data/examples/inputs.jsonl)
3. До запуска LLM самостоятельно найдите доказательства и заполните `manual.jsonl` с теми же `instance_id`. В `supporting_eids` укажите ID блоков статьи. Запишите вердикт, обоснование, свой логин GitHub в `annotator_id` и фактическое время в минутах. Для черновика используйте `method: "manual"`, `review_status: "draft"`, `reviewer_id: null` и пустой `changes_from_raw`. [Синтетический пример ручной записи](data/examples/manual.jsonl)
4. Проверьте свою папку из корня репозитория и откройте pull request в `main`. Замените `P016` на ID своей статьи. В выводе для готовой статьи количество утверждений и ручных записей должно совпадать.

```bash
python -m pip install -r requirements.txt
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
- `src/` содержит модули для двух методов, `schemas/` задаёт форматы данных, `scripts/` предназначен для валидации и расчёта метрик.
- `reports/` содержит общий отчёт и описание вклада участников.

Сейчас в репозитории есть папки для разметки по статьям, скрипт её проверки и сборки, схемы, метаданные и синтетические примеры в `data/examples/`. Реализация методов и рабочая разметка будут добавлены командой.

## Команды запуска после реализации

```bash
python -m pip install -r requirements.txt
python run.py --method baseline --input data/submission/inputs.jsonl --output data/submission/llm_raw.jsonl
python run.py --method agent --input data/submission/inputs.jsonl --output data/submission/agent_raw.jsonl
python scripts/validate.py --kind input --path data/submission/inputs.jsonl
python scripts/check_submission.py --data-dir data/submission
python scripts/score.py --gold data/submission/final_annotations.jsonl --pred data/submission/agent_raw.jsonl
```

Структура и JSON-схемы взяты из [шаблона задания](https://github.com/mcpushka/project-repo/tree/314a311).
