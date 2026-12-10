# Вклад участников

## Impuls3gg / Gadel Mahmutov

- Подготовил машиночитаемую статью CAR-bench (P016), шесть утверждений и их ручную разметку. [PR № 2](https://github.com/Impuls3gg/sciaudit-student/pull/2)
- Добавил инструменты конвертации PDF и ручной разметки, запуск Qwen в JupyterLab, baseline, поиск и перепроверку агента, валидацию и метрики. [Инструменты](https://github.com/Impuls3gg/sciaudit-student/commit/2390af8) · [Qwen](https://github.com/Impuls3gg/sciaudit-student/commit/ea8c556) · [Baseline](https://github.com/Impuls3gg/sciaudit-student/pull/6) · [Агент](https://github.com/Impuls3gg/sciaudit-student/pull/8) · [Проверки и метрики](https://github.com/Impuls3gg/sciaudit-student/pull/11)
- Собрал входы и результаты прогонов. Провёл семь независимых ревью HawkBench и отдельно задокументировал сверку двух спорных случаев с PDF. [Прогоны](https://github.com/Impuls3gg/sciaudit-student/pull/9) · [Ревью](https://github.com/Impuls3gg/sciaudit-student/pull/3) · [Сверка с PDF](https://github.com/Impuls3gg/sciaudit-student/pull/4)

## avklesov

- Подготовил CoTA (P062), шесть утверждений и ручную разметку. [PR № 5](https://github.com/Impuls3gg/sciaudit-student/pull/5)
- Проверил шесть утверждений CAR-bench и предложил уточнение вердикта P016_C04. Собрал 19 согласованных аннотаций и обновил файл ревью. [Ревью P016](https://github.com/Impuls3gg/sciaudit-student/pull/7) · [Итоговые аннотации](https://github.com/Impuls3gg/sciaudit-student/pull/10)

## mishin-mikhail

- Подготовил HawkBench (P068), семь утверждений и ручную разметку. [PR № 1](https://github.com/Impuls3gg/sciaudit-student/pull/1)
- Согласовал выводы по шести утверждениям CoTA. Записи включены в общий файл ревью. [PR № 10](https://github.com/Impuls3gg/sciaudit-student/pull/10)

## Проверка ответов и устойчивость

- **Impuls3gg** сверил 12 ответов по P016 с PDF, записал время и подтвердил эквивалентность 16 вариантов устойчивости. [Baseline](../data/submission/llm_corrected.jsonl) · [Агент](../data/submission/agent_corrected.jsonl) · [Проверка вариантов](../data/robustness/manifest.jsonl)
- **avklesov** сверил 12 ответов по P062 с PDF и записал время. [Baseline](../data/submission/llm_corrected.jsonl) · [Агент](../data/submission/agent_corrected.jsonl)
- **mishin-mikhail** сверил 14 ответов по P068 с PDF и записал время. [Baseline](../data/submission/llm_corrected.jsonl) · [Агент](../data/submission/agent_corrected.jsonl)
