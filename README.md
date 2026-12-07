# AskPupkin · ДЗ5

Сайт вопросов и ответов с полнотекстовым поиском, обновлением ответов по WebSocket,
почтовыми уведомлениями и кэшируемой правой колонкой.

## Запуск на macOS

Откройте Docker Desktop и дождитесь запуска Docker Engine. Все команды выполняются
из корня репозитория. Для нового клона подготовьте `.env.docker` один раз:

```sh
cp -n .env.example .env.docker
```

В `.env.docker` укажите `DB_HOST=db`, `REDIS_HOST=redis`, `EMAIL_HOST=maildev`
и `CENTRIFUGO_API_URL=http://centrifugo:8000/api/publish`. Заполните `DB_PASSWORD`,
`SECRET_KEY`, `CENTRIFUGO_HTTP_API_KEY` и
`CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY`. Для каждого значения можно отдельно
выполнить `openssl rand -hex 32`. Если PostgreSQL уже использует том ДЗ5,
оставьте текущий пароль базы.

```sh
docker compose --env-file .env.docker up --build -d
docker compose --env-file .env.docker ps
docker compose --env-file .env.docker exec web python manage.py createsuperuser
```

- Сайт и поиск по вопросам открываются на [localhost:8001](http://localhost:8001/).
- Админка открывается на [localhost:8001/admin/](http://localhost:8001/admin/).
- Почта разработки доступна в [MailDev](http://localhost:1080/).

Compose применяет миграции и собирает статику при запуске Django. PostgreSQL,
Redis, статика и аватарки хранятся в именованных томах проекта `askpupkin-hw5`.
Для остановки с сохранением данных используйте `docker compose --env-file .env.docker down`.

## Проверка функций

1. Зарегистрируйте пользователя с email, создайте вопрос и откройте его
   в обычном окне браузера и в приватном окне. В одном окне отправьте ответ.
   Во втором карточка появится автоматически. После шести ответов откройте
   вторую страницу и добавьте ещё один ответ из другого окна. На второй
   странице появится уведомление со ссылкой на обновление.
2. Откройте MailDev. У автора вопроса должно появиться письмо со ссылкой на ответ.
3. Введите в шапке слово из заголовка или текста вопроса. После паузы в 300 мс
   появятся ссылки на подходящие вопросы. Поиск использует словарь PostgreSQL
   `russian` и индекс GIN.
4. Правая колонка выводит до 10 тегов по числу вопросов за три календарных
   месяца и до 10 авторов по лучшему положительному рейтингу их вопроса
   или ответа за семь дней. Celery Beat по умолчанию обновляет оба кэша
   каждые пять минут. При промахе Django заполняет кэш из PostgreSQL.

```sh
docker compose --env-file .env.docker exec web python manage.py test
docker compose --env-file .env.docker logs -f celery celerybeat centrifugo
```

Для тестовых данных можно выполнить `docker compose --env-file .env.docker exec web python manage.py fill_db 2`.
Команда добавит 2 пользователей, 20 вопросов, 200 ответов, 2 тега и 400 оценок.
Пароли тестовым пользователям не задаются. Для проверки email используйте аккаунт
с заполненным адресом.
