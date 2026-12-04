# Customer: справка для ЛР6

Клиент хранит имя, категорию и статус обслуживания. Сервис проверяет доступность клиента и дополнительные условия операции.

Здесь перечислены типы текущей работы. Что требуется реализовать и какие файлы можно менять, указано в [TASK.md](TASK.md).

## Предметные объекты и исполнители

| Тип и конструктор | Публичные действия и свойства | Файл |
|---|---|---|
| `Customer(customer_id, name, category, online_consent=False)` | `customer_id`, `name`, `category`, `online_consent`, `status`, `block()`, `activate()`, `close()`, `availability()`, `describe()` | `app/domain/customer.py` |
| `CustomerEligibilityRule()` | `check(entity, context)` | `app/domain/eligibility.py` |
| `AllowedCategoryRule(values)` | `check(entity, context)` | `app/domain/eligibility.py` |
| `AllowedOperationRule(values)` | `check(entity, context)` | `app/domain/eligibility.py` |
| `OnlineConsentRule()` | `check(entity, context)` | `app/domain/eligibility.py` |
| `EligibilityRuleGroup(rules)` | `check(entity, context)` | `app/domain/eligibility.py` |
| `ChannelEligibilityRule(allowed_channels)` | `check(entity, context)` | `app/domain/eligibility.py` |

Свойства читаются без скобок. Поля объекта-значения не меняются присваиванием; результат операции создаётся отдельно. Для наследника без собственного конструктора показаны аргументы конструктора базового класса.

## Вызов сервиса

| Метод | Сигнатура |
|---|---|
| `__init__` | `CustomerService(repository, rules=())` |
| `register` | `register(entity)` |
| `get` | `get(key)` |
| `block` | `block(key)` |
| `activate` | `activate(key)` |
| `close` | `close(key)` |
| `check` | `check(key, context)` |

`app/api.py` — готовая внешняя граница; не изменяйте её. Вызов попадает в сервис из указанного модуля. Подробные примеры создания входных объектов находятся в открытых тестах текущей папки.

В `app/services/assembly.py` находятся стандартные конфигурации. Переданный объект сохраняется, а отсутствие обозначается `None`. Пустой список или словарь не равен отсутствию настройки. Копия контейнера не означает копирования исполнителей.

Сигнатура сборки: `build_service(repository=None, rules=None)`.

## Готовые результаты и ошибки

`DomainError` находится в `app/support/errors.py`; код доступен через `error.code`. В разрешённых методах используйте готовые проверки, а не новую иерархию исключений.

`CheckResult(True)` означает разрешение. `CheckResult(False, code)` означает отказ, а не изменение статуса объекта. Некорректный тип результата правила вызывает `INVALID_RESULT`. При записи или списании сервис преобразует предусмотренный отказ в `DomainError` до изменения данных.

## Проверка поведения

`tests/test_contract.py` и `tests/test_review_contract.py` проверяют предметные правила. `tests/test_progression.py` проверяет последовательности обращений и настройки текущей работы. Ни один результат теста не является командой менять защищённый API или тесты.

Ожидаемый стартовый результат — в [STARTER-STATE.md](STARTER-STATE.md). Проверка из корня проекта: `python check.py lab06`.
