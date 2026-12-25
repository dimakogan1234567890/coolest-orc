# Самый крутой орк

Карточная игра для 2–4 человек. Участники собирают комбинации на пяти территориях. В этом репозитории можно проверить правила игры, раздачу, повтор хода и расчёт очков на воспроизводимой партии. Сетевой режим описан в контракте. Запускать сервер или устанавливать Unity для примера не требуется.

**Версия cp4-docs.** Ответственный — Коган Дмитрий Андреевич. [Изменения](CHANGELOG.md) · [Сценарий демонстрации](docs/defense/demo.md) · [Презентация](docs/defense/pitch.pdf) · [Запись](docs/defense/demo.cast)

## Запуск

Из корня репозитория в терминале с Python 3.12 выполнить одну команду.

```sh
python -m model.demo
```

Создатель и гость входят в одну локальную комнату. Старт от имени гостя отклоняется. После старта создателем пример проходит до итога за 46 ходов со счётом 3 к 2. Состояние хранится в памяти до выхода. Остановка автоматическая, для прерывания достаточно Ctrl+C.

## Проверки

В чистой виртуальной среде Python 3.12 выполнить следующие команды. Для установки зависимостей требуется доступ к PyPI. Достаточно одного процессора и 2 ГБ свободной памяти для локальной проверки.

```sh
python -m pip install -r requirements-dev.txt
python checks.py
```

[GitHub Actions](https://github.com/dimakogan1234567890/coolest-orc/actions/workflows/checks.yml) повторяет запуск при push и создании PR. Результаты содержат версии, SHA, тесты, хеши входных файлов и покрытие. Локально они попадают в `results/`. Инструкция для проверяющего — [ПСИ](docs/acceptance/psi.md).

## Контрольные точки

| Срез | Изменения | Где проверить |
|---|---|---|
| [cp1-r3](https://github.com/dimakogan1234567890/coolest-orc/commit/39e3fd7913200267eb2ea381aa797df94e6309c3) | Цели, требования и границы MVP | [Паспорт](docs/product/brief.md), [карта историй](docs/requirements/usm.svg), [исходник](docs/requirements/usm.mmd), [истории](docs/requirements/stories.md), [правила](docs/requirements/rules.md), [НФТ](docs/requirements/nfr.md), [план](docs/plan/backlog.md) |
| [cp2-docs](https://github.com/dimakogan1234567890/coolest-orc/commit/8d6d6a64439a5df17530b32010c56d47cac9f473) | Проект архитектуры, решения и контракт | [Схемы](docs/architecture/architecture.md), [ADR-001](docs/adr/ADR-001.md), [ADR-002](docs/adr/ADR-002.md), [ADR-003](docs/adr/ADR-003.md), [API](docs/api/contract.md), [OpenAPI](api/openapi.json), [примеры](api/examples.http) |
| [cp3-docs](https://github.com/dimakogan1234567890/coolest-orc/commit/59193a2be0a48d8a249856e030d2848692b96b93) | Локальные сценарии, проверки модели и контракта, программа испытаний | [Демо](docs/defense/demo.md), [план](docs/quality/plan.md), [матрица](docs/requirements/traceability.md), [ПСИ](docs/acceptance/psi.md), [результаты](docs/quality/report.md), [CI](https://github.com/dimakogan1234567890/coolest-orc/actions/runs/51698698731) |
| [cp4-docs](https://github.com/dimakogan1234567890/coolest-orc/commit/cp4-docs) | Протокол, эксплуатация, ограничения, материалы пилота | [Приёмка](docs/acceptance/protocol.md), [НФТ](docs/quality/report.md), [эксплуатация](docs/operations/runbook.md), [поставка](docs/operations/release.md), [демо](docs/defense/demo.md), [CI](https://github.com/dimakogan1234567890/coolest-orc/actions?query=branch%3Akt-4-docs) |

Ссылки на срезы открывают соответствующие коммиты. Точный SHA текущего среза выдаёт `git rev-parse HEAD`. Суффикс `-docs` обозначает частичный комплект. В нём нет развёрнутого сетевого MVP, контейнерной поставки или подтверждения полной приёмки. Статусы отражены в [протоколе](docs/acceptance/protocol.md).

## Ответственность и проверка

Работа индивидуальная. При подготовке текстов, примеров и тестов использовался Codex. Разбор решений и подтверждение личного вклада остаются за автором.

| Область | Материал | Способ проверки |
|---|---|---|
| Требования и модель данных | Паспорт, ADR, [матрица](docs/requirements/traceability.md) | Сопоставление US, критериев и AT |
| Правила и демонстрация | [Модель](model/rules.py), [сценарий](model/demo.py) | [Тесты правил](tests/test_rules.py) и повторная партия |
| Контракт и автоматизация | [Схемы ответов](api/openapi.json), [проверки](tests/test_contract.py), [workflow](.github/workflows/checks.yml) | [Лог](docs/quality/offline.txt) и [запуск CI](https://github.com/dimakogan1234567890/coolest-orc/actions/runs/51698052886) |
| Подготовка к приёмке | [Протокол](docs/acceptance/protocol.md), [операции](docs/operations/runbook.md), [пилот](docs/defense/pitch.pdf) | Сверка ограничений и повторный запуск демонстрации |
