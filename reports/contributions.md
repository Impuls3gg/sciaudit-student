# Вклад участников команды token destroyers

## Гадель Махмутов

Подготовил CAR-bench (P016) и разметил шесть утверждений. Реализовал конвертацию PDF, форму разметки, запуск Qwen в JupyterLab, baseline, поиск и перепроверку агента, валидацию и метрики. Собрал входные данные и результаты прогонов.

Проверил семь утверждений HawkBench. Два спорных случая отдельно сверил с PDF. Проверил 12 ответов моделей по P016 с замером времени и подтвердил эквивалентность 16 вариантов для эксперимента на устойчивость.

[Разметка P016](https://github.com/Impuls3gg/sciaudit-student/pull/2), [инструменты разметки](https://github.com/Impuls3gg/sciaudit-student/commit/2390af8), [Qwen](https://github.com/Impuls3gg/sciaudit-student/commit/ea8c556), [baseline](https://github.com/Impuls3gg/sciaudit-student/pull/6), [агент](https://github.com/Impuls3gg/sciaudit-student/pull/8), [прогоны](https://github.com/Impuls3gg/sciaudit-student/pull/9), [метрики](https://github.com/Impuls3gg/sciaudit-student/pull/11).

[Ревью HawkBench](https://github.com/Impuls3gg/sciaudit-student/pull/3), [сверка спорных случаев](https://github.com/Impuls3gg/sciaudit-student/pull/4), [подтверждение вариантов](../data/robustness/manifest.jsonl).

## Алексей Клёсов

Подготовил CoTA (P062) и разметил шесть утверждений. Выполнил независимое ревью шести утверждений CAR-bench, предложил уточнение для P016_C04 и собрал 19 согласованных аннотаций.

Проверил 12 ответов моделей по CoTA с замером времени. Собрал итоговые результаты эксперимента и материалы для сдачи.

[Разметка P062](https://github.com/Impuls3gg/sciaudit-student/pull/5), [ревью P016](https://github.com/Impuls3gg/sciaudit-student/pull/7), [итоговые аннотации](https://github.com/Impuls3gg/sciaudit-student/pull/10), [отчёт и результаты](https://github.com/Impuls3gg/sciaudit-student/pull/12).

## Михаил Мишин

Подготовил HawkBench (P068) и разметил семь утверждений. Согласовал выводы по шести утверждениям CoTA и проверил 14 ответов моделей по HawkBench с замером времени.

[Разметка P068](https://github.com/Impuls3gg/sciaudit-student/pull/1), [ревью CoTA](https://github.com/Impuls3gg/sciaudit-student/pull/10), [исправления ответов](https://github.com/Impuls3gg/sciaudit-student/pull/12).
