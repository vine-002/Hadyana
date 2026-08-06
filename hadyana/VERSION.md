# Hadyana Version History

## v2.1 — Live React search/filter widget (2026-08-05)
- Replaced the server-rendered, full-page-reload filter form on the recipe list page with a React 18 widget (loaded via CDN, no build step) that live-filters against the REST API
- Search, category, difficulty, cooking time, province, and vegetarian filters all update results instantly without a page reload
- Favorite toggling wired up client-side (session auth + CSRF)
- API: `province`, `is_vegetarian` added as filterable/serialized fields on `/api/v1/recipes/`; added `?time=quick|medium|long` range filtering and `province_display`/`difficulty_display` output fields
- `recipe_list` view simplified — filtering/pagination now lives entirely in the widget calling the API

## v2.0 — REST API for Flutter (2026-07-11)
- Added Django REST Framework as the primary API layer for a Flutter mobile frontend
- JWT authentication (`djangorestframework-simplejwt`): register, login, refresh, me
- Full CRUD API for recipes with nested, writable ingredients/steps
- Read-only categories API
- Search (`?search=`), category/difficulty filters, ordering, and pagination
- `mine`, `favorites`, and `toggle_favorite` custom recipe endpoints
- Owner-only edit/delete permission (`IsOwnerOrReadOnly`)
- CORS enabled (django-cors-headers) so a Flutter app on a different origin can connect
- Original server-rendered web app kept intact for browser-based testing/admin use

## v1.0 — Initial release (2026-07-11)
- Django project scaffolded (SQLite by default, Postgres-ready via DATABASE_URL)
- Models: Category, Recipe, Ingredient, Step, Favorite
- User auth: signup, login, logout
- Users can create, edit, and delete their own recipes (with photo upload)
- Ingredient & step management via inline formsets on the recipe form
- Search (title/description/ingredient) and category + difficulty filters
- Favorites/bookmarks per user
- Django admin configured for moderation
- Zimbabwe-flag-inspired Bootstrap 5 theme
- `seed_categories` management command for starter categories
- Deployment-ready: Procfile, whitenoise, dj-database-url, gunicorn
