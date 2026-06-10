Описание таблиц

users — id, email (unique), password_hash, first_name, last_name, middle_name, is_active (для мягкого удаления), created_at, updated_at.

roles — id, name (unique), description.
Например: admin, manager, viewer.

permissions — id, resource, action, description, с unique(resource, action).
Например: (documents, read), (documents, delete), (reports, create).

user_roles — связь many-to-many: user_id + role_id.

role_permissions — связь many-to-many: role_id + permission_id.

token_blacklist — jti (PK), user_id, expires_at.

# Auth & RBAC — собственная система аутентификации и авторизации

Backend реализован на **Django REST Framework + PostgreSQL**. Аутентификация
и авторизация реализованы вручную, не «из коробки»: выпуск/проверка JWT, authentication-class
и система прав на основе пар `(ресурс, действие)` - реализованы самостоятельно.

> `django.contrib.auth` оставлен в `INSTALLED_APPS` только ради хешеров паролей
> (PBKDF2) и класса `AnonymousUser`. Модель пользователя, логин, выдача токенов
> и проверка прав — полностью свои.

## Аутентификация vs авторизация

|                | Вопрос            | Где                          | Ошибка при отказе    |
| -------------- | ----------------- | ---------------------------- | -------------------- |
| Аутентификация | «Кто ты?»         | `accounts/authentication.py` | **401 Unauthorized** |
| Авторизация    | «Что тебе можно?» | `access/permissions.py`      | **403 Forbidden**    |

`401` — по запросу не удалось определить пользователя (нет/битый/отозванный токен).
`403` — пользователь определён, но нужного права `(ресурс, действие)` у него нет.

Корректное разделение 401/403 обеспечивает метод `authenticate_header()` в
authentication-class.

## Модель доступа — RBAC с правами `(resource, action)`

Под правом подразумевается, что это не абстрактная метка, а **пара «ресурс + действие»**, например
`(documents, read)` или `(reports, delete)`. Роль агрегирует набор таких прав,
пользователю назначаются роли. Проверка «можно ли пользователю сделать X над Y»
сводится к поиску пары `(Y, X)` среди прав всех его ролей.

Пример: роль `viewer` имеет права `(documents, read)` и `(reports, read)`.
Пользователь с этой ролью, делая `GET /api/documents` (действие `read`
над ресурсом `documents`), получит 200 — нужная пара есть. А на
`POST /api/documents` (действие `create`) получит 403 — такой пары у него нет.

### Таблицы

| Таблица            | Назначение                                               |
| ------------------ | -------------------------------------------------------- |
| `users`            | пользователи; `is_active=False` — мягко удалённый        |
| `roles`            | роли (`admin`, `manager`, `viewer`, …)                   |
| `permissions`      | права-атомы: `(resource, action)`, уникальная пара       |
| `user_roles`       | связка many-to-many: какой пользователь какие роли имеет |
| `role_permissions` | связка many-to-many: какая роль какие права даёт         |
| `token_blacklist`  | отозванные refresh-токены (для logout)                   |

Связи:

```
User  ──< user_roles >──  Role  ──< role_permissions >──  Permission
                                                          (resource, action)
```

Проверка прав:

```python
Permission.objects.filter(
    role_links__role__user_links__user=self,
    resource=resource, action=action,
).exists()
```

### Применение `token_blacklist`

JWT по своей природе stateless — выпущенный токен валиден до истечения `exp` и
«отозвать» его нельзя. Но задание требует, чтобы **logout реально разлогинивал**,
а мягко удалённый пользователь **не мог войти**. Поэтому добавлена капля
состояния:

- выдаются два токена: короткий `access` (15 мин) и долгий `refresh` (7 дней);
- при **logout** `jti` (идентификатор) refresh-токена кладётся в `token_blacklist`
  следовательно по нему больше нельзя получить новый `access`;
- при каждом запросе проверяется, что токен не отозван, а также `user.is_active`.

Это позволяет с помощью одного механизма реализовать и logout, и мягкое удаление.

## Запуск

### Быстрый старт на SQLite (без БД)

```bash
pip install -r requirements.txt
export USE_SQLITE=1
python manage.py migrate
python manage.py seed_rbac
python manage.py runserver
```

### С PostgreSQL (рекомендуется)

```bash
cp .env.example .env
docker compose up -d db
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_rbac
python manage.py runserver
```

## Тестовые пользователи (создаёт `seed_rbac`)

| Email               | Пароль         | Роль    | Права                                      |
| ------------------- | -------------- | ------- | ------------------------------------------ |
| admin@example.com   | `Admin12345`   | admin   | всё + управление правилами (`rbac:manage`) |
| manager@example.com | `Manager12345` | manager | read/create/update для documents и reports |
| viewer@example.com  | `Viewer12345`  | viewer  | только read                                |

## Эндпоинты

### Аутентификация (`/api/auth/`)

| Метод  | Путь        | Доступ | Назначение                                    |
| ------ | ----------- | ------ | --------------------------------------------- |
| POST   | `/register` | все    | регистрация (имя, email, пароль, повтор)      |
| POST   | `/login`    | все    | вход по email+паролю → `access` + `refresh`   |
| POST   | `/refresh`  | все    | обновить `access` по `refresh`                |
| POST   | `/logout`   | вход   | отзыв `refresh` (в теле `{"refresh": "..."}`) |
| GET    | `/me`       | вход   | профиль                                       |
| PATCH  | `/me`       | вход   | обновить профиль                              |
| DELETE | `/me`       | вход   | мягкое удаление (`is_active=False`)           |

### Управление правилами — только admin (`/api/admin/`)

| Метод                | Путь                      | Назначение                                              |
| -------------------- | ------------------------- | ------------------------------------------------------- |
| GET / POST           | `/roles`                  | список / создание ролей                                 |
| GET/PUT/PATCH/DELETE | `/roles/<id>`             | чтение / изменение / удаление роли                      |
| POST / DELETE        | `/roles/<id>/permissions` | выдать / отозвать право у роли (`{"permission_id": N}`) |
| GET / POST           | `/permissions`            | список / создание прав                                  |
| GET/PUT/PATCH/DELETE | `/permissions/<id>`       | чтение / изменение / удаление права                     |
| GET                  | `/users/<uuid>/roles`     | эффективные роли и права пользователя                   |
| POST / DELETE        | `/users/<uuid>/roles`     | назначить / снять роль (`{"role_id": N}`)               |

### Бизнес-объекты (моки, `/api/`)

`GET/POST/DELETE /api/documents`, `GET/POST /api/reports` — отдают фиктивные
данные при наличии прав, иначе 401/403. Метод HTTP маппится в действие:
`GET→read`, `POST→create`, `PUT/PATCH→update`, `DELETE→delete`.

## Пример

```bash
# вход
curl -s -X POST localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"viewer@example.com","password":"Viewer12345"}'
# -> {"access":"...","refresh":"..."}

# чтение разрешено
curl -s localhost:8000/api/documents -H "Authorization: Bearer <access>"   # 200

# создание запрещено для viewer
curl -s -X POST localhost:8000/api/documents -H "Authorization: Bearer <access>"  # 403

# без токена
curl -s localhost:8000/api/documents    # 401
```

## Структура

```
config/      настройки, корневые urls
accounts/    пользователи + аутентификация (модели, JWT, authentication-class)
access/      RBAC (роли, права, связки, permission-классы, admin-API, seed)
business/    mock-объекты бизнес-приложения
```
