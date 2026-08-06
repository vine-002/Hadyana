# Hadyana 🍲

**Zvokudya zveVaZimbabwe** — a Django web app for traditional Zimbabwean recipes,
shared and browsed by the community.

## Architecture (v2.0)

Hadyana is now split for a **Flutter mobile frontend + Django REST API backend**,
matching the project proposal:

```
Flutter Mobile App  →  REST API (/api/v1/)  →  Django Backend  →  PostgreSQL/SQLite  →  Media storage
```

The original server-rendered web pages (browser UI) are still included and working —
useful for quick testing and for admins — but the **API is now the primary interface**
that the Flutter app should talk to.

## API Endpoints (v2.0)

Base URL: `/api/v1/`

**Auth (JWT)**
| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/register/` | Create an account, returns `access` + `refresh` tokens |
| POST | `/auth/login/` | Log in, returns `access` + `refresh` tokens |
| POST | `/auth/refresh/` | Exchange a `refresh` token for a new `access` token |
| GET | `/auth/me/` | Current user's profile (requires `Authorization: Bearer <access>`) |

**Categories**
| Method | Endpoint | Description |
|---|---|---|
| GET | `/categories/` | List all categories |
| GET | `/categories/{slug}/` | Category detail |

**Recipes**
| Method | Endpoint | Description |
|---|---|---|
| GET | `/recipes/` | List published recipes. Supports `?search=`, `?category__slug=`, `?difficulty=`, `?ordering=` |
| POST | `/recipes/` | Create a recipe (auth required) — send `multipart/form-data` for image upload, with nested `ingredients` and `steps` |
| GET | `/recipes/{slug}/` | Recipe detail |
| PUT/PATCH | `/recipes/{slug}/` | Update a recipe (author or staff only) |
| DELETE | `/recipes/{slug}/` | Delete a recipe (author or staff only) |
| GET | `/recipes/mine/` | The logged-in user's own recipes |
| GET | `/recipes/favorites/` | The logged-in user's favorited recipes |
| POST | `/recipes/{slug}/toggle_favorite/` | Save/unsave a recipe (auth required) |

All list endpoints are paginated (12 per page) with `?page=`.

You can also browse the API interactively at `/api/v1/recipes/` in a browser
(DRF's browsable API) after logging in at `/api-auth/login/`.

## Features (v1.0)

- Browse recipes by category (Sadza, Muriwo, Nyama, Drinks, Snacks, Breakfast, Desserts)
- Search recipes by title, description, or ingredient
- Filter by difficulty (Easy / Medium / Hard)
- User accounts: sign up, log in, log out
- Logged-in users can submit their own recipes (title, photo, ingredients, steps, prep/cook time, servings)
- Users can edit/delete their own recipes; only the author (or a staff admin) can
- Save/favorite recipes to a personal list
- Django admin for moderating recipes and managing categories
- Responsive Bootstrap 5 UI with a Zimbabwe-flag-inspired theme
- Ready for deployment on Railway.app (Procfile + whitenoise + dj-database-url included)

## Local Setup

```bash
# 1. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate   # on Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run migrations
python manage.py makemigrations
python manage.py migrate

# 4. Seed the starter categories
python manage.py seed_categories

# 5. Create an admin account
python manage.py createsuperuser

# 6. Run the dev server
python manage.py runserver
```

Visit `http://127.0.0.1:8000/` to see the site, and `http://127.0.0.1:8000/admin/`
to manage categories and recipes.

## Deploying to Railway.app

1. Push this project to a GitHub repo.
2. Create a new Railway project from that repo.
3. Add a PostgreSQL plugin — Railway will set `DATABASE_URL` automatically.
4. Set environment variables in Railway:
   - `HADYANA_SECRET_KEY` — a long random string
   - `HADYANA_DEBUG` — `False`
   - `HADYANA_ALLOWED_HOSTS` — your Railway domain (e.g. `hadyana.up.railway.app`)
   - `HADYANA_CORS_ALLOW_ALL` — `False` once you know your Flutter app's exact origin(s); otherwise leave `True` for early development
5. Railway will run `pip install -r requirements.txt`, then the `release` command
   in the `Procfile` runs migrations automatically before each deploy.
6. After the first deploy, run once via Railway's shell/CLI:
   ```bash
   python manage.py createsuperuser
   python manage.py seed_categories
   ```
7. Add `python manage.py collectstatic --noinput` as a build step if it isn't
   already picked up automatically (whitenoise serves the static files).

## Project Structure

```
hadyana/
├── hadyana/            # Project settings, URLs, WSGI/ASGI
├── recipes/            # Main app: models, views, forms, templates, admin
│   ├── management/commands/seed_categories.py
│   ├── templates/recipes/
│   ├── templates/registration/   # login & signup
│   └── static/recipes/css/style.css
├── templates/base.html # Shared site layout
├── media/               # User-uploaded recipe photos
├── requirements.txt
├── Procfile
└── manage.py
```

## Notes

- Version numbers for future zips will bump here (v1.0 → v1.1, etc.) as features are added.
- Next ideas for v1.1: recipe ratings/comments, PWA support, Shona/English toggle.
