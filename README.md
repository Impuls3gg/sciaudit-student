# SciAudit Student

Учебный проект по проверке научных утверждений. На одном наборе из минимум 18 утверждений сравниваем ручную разметку, однопроходную LLM и Python-агента. Агент ищет доказательства по всему доступному тексту статьи, выносит вердикт и перепроверяет его отдельным шагом.

## Статьи команды

| № в каталоге | ID в проекте | Статья |
|---|---|---|
| 16 | `P016` | [CAR-bench: Evaluating the Consistency and Limit-Awareness of LLM Agents under Real-World Uncertainty](https://aclanthology.org/2026.acl-long.1886/) |
| 62 | `P062` | [Are Large Language Models Ready for Multi-Turn Tabular Data Analysis?](https://proceedings.mlr.press/v267/li25aj.html) |
| 68 | `P068` | [HawkBench: Investigating Resilience of RAG Methods on Stratified Information-Seeking Tasks](https://proceedings.neurips.cc/paper_files/paper/2025/hash/59fe60482e2e5faf557c37d121994663-Abstract-Datasets_and_Benchmarks_Track.html) |

Предлагаемый план эксперимента использует № 16 и № 62 для настройки и № 68 для контрольной оценки после фиксации модели, промптов и алгоритма.

## Данные и код

- `data/papers/` хранит полные структурированные тексты. Каждый абзац, таблица или подпись имеет стабильный `bid`. При ограничениях на распространение используем ссылку и воспроизводимый способ подготовки текста.
- `data/submission/` содержит метаданные, входы, ручную разметку, сырые и исправленные ответы, независимые проверки и согласованные метки. Идентификатор утверждения, например `P016_C01`, одинаков во всех записях об этом утверждении. На вход подаются утверждение и путь к полной статье.
- `data/robustness/` хранит отдельный эксперимент с перефразированием утверждений и изменением форматирования статей при сохранении смысла.
- `src/` содержит модули для двух методов, `schemas/` задаёт форматы данных, `scripts/` предназначен для валидации и расчёта метрик.
- `reports/` содержит общий отчёт и описание вклада участников.

Сейчас в репозитории есть структура, схемы, метаданные и синтетические примеры в `data/examples/`. Реализация методов и рабочая разметка будут добавлены командой.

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
