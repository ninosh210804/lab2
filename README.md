# Blog API

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements/dev.txt
python manage.py migrate
python manage.py seed
python manage.py createsuperuser
python manage.py runserver
celery -A config worker --loglevel=info    # in a second terminal, Redis must be running
```

Redis and Celery are described [below](#redis-and-celery).

## Seeding

```bash
python manage.py seed [--users 20] [--posts 100] [--comments 500] [--clear]
```

Example:

```bash
python manage.py seed --users 50 --posts 300 --comments 1500
```

`--clear` removes seeded content and users while preserving superusers.

## ORM queries

Run all read-only ORM examples with:

```bash
python manage.py queries
```

Run one query by number, or include the SQL Django executed:

```bash
python manage.py queries --number 31
python manage.py queries --number 6 --sql
```

Queries 40–44 change data, so they run only when selected explicitly with
`--number`. For example:

```text
$ python manage.py queries --number 6 --sql
6 has_drafts - 1 SQL query
Result: True
SELECT 1 AS "a" FROM "blog_post" WHERE "blog_post"."status" = 'draft' LIMIT 1
```

For list results, the command displays up to five rows and the total row count.

## API

JSON REST API. URLs have no `/` at the end. Import `docs/blog-api.postman_collection.json`
into Postman: the *Login* request saves the tokens into collection variables.

### Getting a token

1. `POST /api/auths/v1/users/register` with `{"email": "...", "password": "..."}` (optional `first_name`, `last_name`),
   or use a seeded user (the password is `SEED_PASSWORD` from `apps/blog/management/commands/seed.py`).
2. `POST /api/auths/v1/users/login` with `{"email": "...", "password": "..."}`.
   The tokens are in the **response headers**, not in the body:
   `X-Access-Token` (lives 15 minutes) and `X-Refresh-Token` (lives 1 day).
3. Send the access token in every request that needs it: `Authorization: Bearer <access token>`.
4. After 15 minutes the access token gives `401`. `POST /api/auths/v1/token/refresh` with
   `{"refresh": "<refresh token>"}` returns a new one in the `X-Access-Token` header.

```bash
curl -i -X POST http://127.0.0.1:8000/api/auths/v1/users/login \
  -H 'Content-Type: application/json' \
  -d '{"email": "new.user@example.com", "password": "Str0ng-Pass-9271"}'
```

### Endpoints

| Method   | URL                                   | Who                 | What it does                                                    |
|----------|---------------------------------------|---------------------|-----------------------------------------------------------------|
| `POST`   | `/api/auths/v1/users/register`        | everyone            | Creates a user                                                  |
| `POST`   | `/api/auths/v1/users/login`           | everyone            | Email + password → user data in the body, tokens in the headers |
| `POST`   | `/api/auths/v1/token/refresh`         | everyone            | Refresh token → new access token in the header                  |
| `GET`    | `/api/auths/v1/users/me`              | logged in           | Your profile                                                    |
| `PATCH`  | `/api/auths/v1/users/me`              | logged in           | Changes your `first_name` and `last_name`                       |
| `GET`    | `/api/blog/v1/categories`             | everyone            | All categories, A → Z (cached)                                  |
| `GET`    | `/api/blog/v1/tags`                   | everyone            | All tags, A → Z (cached)                                        |
| `GET`    | `/api/blog/v1/posts`                  | everyone            | Published posts, newest first, 10 per page. `?page=2`, `?category=<slug>` |
| `POST`   | `/api/blog/v1/posts`                  | logged in           | Creates a post. The author is the current user                  |
| `GET`    | `/api/blog/v1/posts/<id>`             | everyone            | One post. A draft: only for its author (others get `404`)       |
| `PATCH`  | `/api/blog/v1/posts/<id>`             | the author          | Changes the post (the slug does not change)                     |
| `DELETE` | `/api/blog/v1/posts/<id>`             | the author or staff | Deletes the post                                                |
| `GET`    | `/api/blog/v1/posts/<id>/comments`    | everyone            | Comments of a published post, oldest first                      |
| `POST`   | `/api/blog/v1/posts/<id>/comments`    | logged in           | Adds a comment to a published post and emails the post's author |

Status codes: `200` read or changed, `201` created, `204` deleted, `400` wrong data,
`401` no token or a bad/old token, `403` not allowed, `404` not found.

## Redis and Celery

Redis does two jobs: the cache for categories and tags (10 minutes) and the queue (broker) for Celery.

### Redis

Start Redis on your computer, then check it:

```bash
docker run -d --name blog-redis -p 6379:6379 redis:7   # or: brew install redis && brew services start redis
redis-cli ping                                          # PONG  (with Docker: docker exec -it blog-redis redis-cli ping)
```

The address is `BLOG_REDIS_URL` (default `redis://localhost:6379/0`). To change it, copy
`config/settings/.env.example` to `config/settings/.env` (ignored by git) and edit it.
If Redis is not running, the categories and tags endpoints answer `500`.

Useful commands:

```bash
redis-cli KEYS "*"            # :1:categories, :1:tags
redis-cli TTL ":1:categories"  # seconds left
redis-cli DEL ":1:categories"  # see a new category at once
```

### Celery worker

When someone comments on a post, the API puts the task `send_new_comment_email` into the queue and
answers at once. The worker sends the email to the post's author (no email for a comment on your own post).
Run it in a second terminal (on Windows add `--pool=solo`):

```bash
celery -A config worker --loglevel=info
```

Emails are **not really sent**: `config/settings/local.py` uses the console email backend, so the
email is printed in the **worker's** terminal. Restart the worker after you change `tasks.py`.
The settings module is chosen from `BLOG_ENV_ID` (default `local`) by `manage.py`, `wsgi`, `asgi` and Celery alike.

## Admin

The Django Unfold administration is available at `/admin/`. It includes seeded content, dashboard statistics, filtering, inline comments, bulk actions, and custom user management.

Screenshots should be placed in `docs/screenshots/`.
