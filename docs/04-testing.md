# ЛР4 — автоматические проверки проекта

Автор: Шурман А. Р. Дата: 16.11.2026. Ветка: lab-4.

## Что проверяется

Работа продолжает [контракт ЛР3](interface-contract.md): POST /api/v1/notes, FR-5 / US-5.
[Тесты](../backend/test/test_interface_contract.py) вызывают реальный маршрут FastAPI через TestClient и используют временную SQLite для каждого теста.

| Проверка | Вход | Ожидаемый результат |
| --- | --- | --- |
| Успешное создание | Текст «  После занятия: 10 минут дыхательной практики.  », токен user | HTTP 200; пробелы удалены, владелец совпадает, запись читается и присутствует в списке ровно один раз |
| Пустой текст | Три пробела, токен user | HTTP 422, loc=[body,text], сообщение о пустом тексте, число заметок не меняется |
| Отсутствующее поле / неверный тип | {}, text=null, text=123 | HTTP 422; missing либо string_type; запись не создаётся |
| Границы длины | 1, 1000 и 1001 символ | HTTP 200, 200 и 422 соответственно |

Всего восемь случаев контракта. Авторизация проходит через настоящий маршрут входа с тестовой учётной записью. База и каталог вложений изолированы в tmp_path; существующие пользовательские файлы не удаляются. Для заметок не нужны MinIO, погода и ключи внешних сервисов. В общих тестах внешние интеграции подменяются заглушками.

## Локальный запуск

Из корня проекта, Python 3.11.9:

```bash
python3.11 -m venv .venv-lab4
.venv-lab4/bin/python -m pip install -r requirements.txt flake8==7.2.0
TESTING=1 SECRET_KEY=lab4-test-secret-not-for-production FILE_STORAGE_PROVIDER=local .venv-lab4/bin/python -m pytest backend/test/test_interface_contract.py -v -o addopts=-ra
.venv-lab4/bin/python -m flake8 backend/app backend/test/test_interface_contract.py --select=E9,F63,F7,F82 --show-source --statistics
```

Без локального Python, в отдельном контейнере без рабочих томов:

```bash
docker build -f backend/Dockerfile -t yogavibe-lab4-test .
docker run --rm -e SECRET_KEY=lab4-test-secret-not-for-production -e FILE_STORAGE_PROVIDER=local yogavibe-lab4-test pytest test/test_interface_contract.py -v -o addopts=-ra
```

Dockerfile устанавливает зависимости из requirements.txt. Для всего backend замените путь теста на test. Рабочий сайт и внешние сервисы запускать не требуется.

## GitHub Actions

[interface-contract.yml](../.github/workflows/interface-contract.yml) запускается при открытии PR в main, новых коммитах и повторном открытии, а также при push в main. Фильтра по путям нет: изменения только документации тоже получают проверку. Python 3.11.9 → установка закреплённых зависимостей → flake8 для ошибок Python → восемь проверок контракта. JUnit-отчёт сохраняется как artifact note-contract-results даже при падении теста. Ошибки не подавляются.

Существующий [Build and Test](../.github/workflows/build-and-test.yml) продолжает выполнять общий набор тестов, линтеры, frontend-сборку, Docker-сборки и проверку Compose. Его итоговый job теперь учитывает также lint-docker.

Для отдельного набора контракта параметр -o addopts=-ra отключает унаследованный порог покрытия всего приложения из pytest.ini. Проверка общего покрытия остаётся в Build and Test; восемь тестов одного маршрута не должны оцениваться как покрытие всего backend.

Описание события: [GitHub Docs — pull_request](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request).

## Демонстрация ошибки и исправления

В первом опубликованном коммите ЛР4 намеренно указано ожидание HTTP 201 вместо контрактного HTTP 200 в test_create_note_contract_success. Это учебная ошибка теста, а не изменение приложения. После фиксации неуспешного прогона ожидаемое значение восстановлено отдельным коммитом.

- [Неуспешный прогон Interface contract](https://github.com/wixucys/yogavibe/actions/runs/43942374040), коммит cd9e4fa8: 1 failed, 7 passed. В журнале test_create_note_contract_success: assert 200 == 201. Подготовка среды и линтер прошли.
- Исправление: вернуть ожидаемый статус 200 согласно контракту ЛР3. Итоговый локальный прогон с актуальным main: 37 passed, в том числе восемь случаев контракта.
- [PR №11](https://github.com/wixucys/yogavibe/pull/11) содержит ссылки на неуспешный и успешный прогоны и итоговый статус слияния. Отчёт JUnit доступен в artifacts каждого прогона.

Слияние и тег lab-4 выполняются только после успешного результата проверок. Внешнее ревью пропускается по решению автора для индивидуального проекта; фиктивное одобрение не оформляется.

## ЛР5 — CR-1

Проверка UI: `CI=true npm --prefix frontend test -- --watchAll=false --runInBand --testPathPattern=NotesScreen.integration`.
Результат 04.12.2026: 3 passed. Исходный список пуст; кнопка и Enter с тремя
пробелами показывают ожидаемую ошибку, createNote не вызывается, список пуст.
Корректный ввод «  Практика  » вызывает сохранение «Практика» и показывает результат.
Это проверка компонента с подменённым API; контракт реального сервера проверяется
набором backend/test/test_interface_contract.py. Ручная приёмка в браузере отдельно.

## ЛР6 — приёмка выпуска

Все команды выполняются из корня: `docker compose run --build --rm -T tests`.
Набор использует отдельные SQLite и временные файлы. Таблица перечисляет
автоматические проверки API; она не заменяет полную браузерную матрицу NFR-1.

| FR / US | Исходное состояние и действие | Ожидаемый результат | Проверка |
| --- | --- | --- | --- |
| FR-1 / US-1 | Новый логин/email; регистрация, вход, refresh, выход | Профиль user; отозванный refresh даёт 401 | test_e2e_auth_login_logout_and_session_recovery |
| FR-2 / US-2 | Четыре ментора с разными городами/стилями; фильтрация | Только совпадающие карточки и корректная пагинация | test_e2e_filters_sorting_and_pagination |
| FR-3 / US-3 | Выбрать существующего ментора и ID 999999 | Правильная цена; неизвестный ID — 404 | test_profile_and_mentor_card |
| FR-4 / US-4 | 90 минут по ставке 1500 | Цена 2250 и сохранённая запись | test_api_persists_price_calculated_by_server |
| FR-4 / US-4 | Частичное пересечение, вложенный интервал, равное начало | 409; соседние интервалы разрешены | test_booking_overlap (6 случаев) |
| FR-4 / US-4 | Две отдельные сессии SQLite одновременно создают одну запись | 200 и 409, в БД одна запись | test_concurrent_requests_keep_one_booking |
| FR-4 / US-4 | completed → отмена | 400, статус completed сохранён | test_completed_booking_cannot_be_cancelled |
| FR-5 / US-5 | Создать, прочесть, обновить и удалить заметку | Новый текст сохранён; удаление успешно | test_e2e_role_based_crud_operations |
| FR-5 / US-5 | Два редактора; второй сохраняет старую версию | 409, текст первого сохранён; чужой доступ 403 | test_note_stale_editor_and_foreign_access |
| FR-5 / US-5 | Пустой текст / границы 1–1000 | 422 для ошибки, 200 для допустимого текста | test_interface_contract.py |
| FR-6 / US-6 | Изменить четыре поля профиля и попытаться передать role | Новые поля сохранены, роль user | test_profile_and_mentor_card |
| FR-8 / US-8 | Ментор меняет описание и завершает своё занятие | Каталог обновлён, занятие completed | test_e2e_role_based_crud_operations; test_mentor_completion_and_user_cancellation |
| FR-9 / US-9 | Деактивация user и попытка понизить последнего admin | User неактивен, последний admin защищён | test_admin_guards_and_summary |
| FR-10 / US-10 | Создать профиль ментора; запросить сводку из двух User | Профиль создан; total_users=2, active_users=1, admins_count=1 | test_e2e_role_based_crud_operations; test_admin_guards_and_summary |

Файлы находятся в backend/test; проверки test_profile_and_mentor_card и остальные
новые ролевые сценарии — в test_release_acceptance.py.

### Наблюдения 04.12.2026

- До дополнительных приёмочных тестов: 45 passed, покрытие 71.43%.
- Новый тест реального API обнаружил ложный 409 при первом редактировании заметки:
  SQLite возвращал naive UTC, клиент — дату с +03:00. Сравнение нормализовано в UTC.
- Frontend: 31 passed (9 наборов), включая три проверки CR-1.
- В браузере localhost: зарегистрирован lab6_demo, пустая заметка показала
  ожидаемую ошибку; «Практика хатха-йоги 30 минут» сохранилась после reload.
- Контейнеры backend/frontend/app healthy, GET /api/health вернул status=ok.
- Полная матрица Chrome/Firefox и восстановление обоих томов по NFR-4 ещё
  не измерены; эти ограничения не помечаются выполненными по результатам API-тестов.

Повторная проверка текущих исходников: **49 passed, покрытие 76.02%**.
Команда при недоступном Docker Hub: `docker run --rm -e SECRET_KEY=lab6-test
-v "$PWD/backend:/app" yogavibe-ts-tests pytest test -q --cov=app --cov-fail-under=65`
(одной строкой). Использован ранее собранный образ зависимостей, исходники
подключены из рабочего дерева. Это не подменяет чистую сборку выпуска.
Повторная сборка через Compose получила EOF/401 от Docker Hub; итоговая
проверка чистого коммита и тег lab-6 до её успеха не заявляются.

Дополнение: **50 passed, покрытие 76.14%** после проверки
`test_extension_conflict_preserves_booking_and_cancel_frees_slot`: увеличение
длительности до пересечения возвращает 409 и сохраняет старые 60 минут;
отмена освобождает интервал для новой записи. Подготовка demo_user/demo_mentor/
demo_admin через seed_demo.py успешна; scripts/smoke.py прошёл все 3 шага
на запущенном Compose-стенде. Локальные lint и production build успешны.
