/**
 * Hadyana recipe search & filter widget.
 *
 * A small React app that replaces the server-rendered filter sidebar +
 * results grid on the recipe list page with a live, instant-updating
 * version backed by the DRF API (/api/v1/recipes/).
 *
 * Loaded straight from CDN builds of React/ReactDOM (see recipe_list.html) -
 * no build step, no JSX, so it deploys the same way as the rest of the app.
 */
(function () {
    'use strict';

    var h = React.createElement;
    var useState = React.useState;
    var useEffect = React.useEffect;
    var useRef = React.useRef;

    var configEl = document.getElementById('recipe-app-config');
    var config = configEl ? JSON.parse(configEl.textContent) : {};

    var PLACEHOLDER_IMG = 'https://placehold.co/400x220?text=Hadyana';

    function getCookie(name) {
        var match = document.cookie.match('(^|;)\\s*' + name + '\\s*=\\s*([^;]+)');
        return match ? decodeURIComponent(match.pop()) : '';
    }

    function buildQueryString(state, page) {
        var params = new URLSearchParams();
        if (state.query) params.set('search', state.query);
        if (state.category) params.set('category__slug', state.category);
        if (state.difficulty) params.set('difficulty', state.difficulty);
        if (state.province) params.set('province', state.province);
        if (state.vegetarian) params.set('is_vegetarian', 'true');
        if (state.time) params.set('time', state.time);
        params.set('page', String(page));
        return params.toString();
    }

    function RecipeCard(props) {
        var recipe = props.recipe;
        var img = recipe.image || PLACEHOLDER_IMG;
        var meta = recipe.total_time_minutes + ' min' + (recipe.province_display ? ' \u00B7 ' + recipe.province_display : '');

        return h('div', { className: 'card recipe-card' },
            h('div', { className: 'recipe-card-media' },
                h('img', { src: img, className: 'card-img-top', alt: recipe.title }),
                config.isAuthenticated && h('button', {
                    type: 'button',
                    className: 'favorite-heart' + (recipe.is_favorited ? ' is-active' : ''),
                    'aria-label': 'Save recipe',
                    onClick: function () { props.onToggleFavorite(recipe); },
                    disabled: props.favoriteBusy
                }, '\u2764')
            ),
            h('div', { className: 'card-body' },
                h('span', { className: 'category-pill' }, recipe.category ? recipe.category.name : ''),
                h('span', { className: 'badge badge-difficulty-' + recipe.difficulty }, recipe.difficulty_display),
                h('h5', { className: 'card-title mt-2' }, recipe.title),
                h('p', { className: 'card-text text-muted small' }, recipe.description.length > 110 ? recipe.description.slice(0, 110) + '\u2026' : recipe.description),
                h('p', { className: 'recipe-meta mb-2' }, meta),
                h('a', { href: '/recipes/' + recipe.slug + '/', className: 'btn btn-hadyana-green btn-sm' }, 'View Recipe')
            )
        );
    }

    function RecipeApp() {
        var initial = {
            query: config.initialQuery || '',
            category: config.initialCategory || '',
            difficulty: '',
            province: '',
            vegetarian: false,
            time: ''
        };

        var filtersState = useState(initial);
        var filters = filtersState[0];
        var setFilters = filtersState[1];

        var searchInputState = useState(initial.query);
        var searchInput = searchInputState[0];
        var setSearchInput = searchInputState[1];

        var pageState = useState(1);
        var page = pageState[0];
        var setPage = pageState[1];

        var dataState = useState({ results: [], count: 0, next: null, previous: null });
        var data = dataState[0];
        var setData = dataState[1];

        var loadingState = useState(true);
        var loading = loadingState[0];
        var setLoading = loadingState[1];

        var errorState = useState(null);
        var error = errorState[0];
        var setError = errorState[1];

        var favoriteBusyState = useState(null);
        var favoriteBusyId = favoriteBusyState[0];
        var setFavoriteBusyId = favoriteBusyState[1];

        var debounceRef = useRef(null);

        // Debounce free-text search into `filters.query`.
        useEffect(function () {
            if (debounceRef.current) clearTimeout(debounceRef.current);
            debounceRef.current = setTimeout(function () {
                setPage(1);
                setFilters(function (prev) {
                    return Object.assign({}, prev, { query: searchInput });
                });
            }, 300);
            return function () { clearTimeout(debounceRef.current); };
        }, [searchInput]);

        // Fetch whenever filters or page change.
        useEffect(function () {
            var controller = new AbortController();
            setLoading(true);
            setError(null);

            fetch(config.recipesUrl + '?' + buildQueryString(filters, page), {
                credentials: 'same-origin',
                signal: controller.signal
            })
                .then(function (res) {
                    if (!res.ok) throw new Error('Could not load recipes right now.');
                    return res.json();
                })
                .then(function (json) {
                    setData(json);
                    setLoading(false);
                })
                .catch(function (err) {
                    if (err.name === 'AbortError') return;
                    setError(err.message);
                    setLoading(false);
                });

            return function () { controller.abort(); };
        }, [filters, page]);

        function updateFilter(key, value) {
            setPage(1);
            setFilters(function (prev) {
                var next = Object.assign({}, prev);
                next[key] = value;
                return next;
            });
        }

        function handleToggleFavorite(recipe) {
            if (favoriteBusyId) return;
            setFavoriteBusyId(recipe.id);
            fetch(config.recipesUrl + recipe.slug + '/toggle_favorite/', {
                method: 'POST',
                credentials: 'same-origin',
                headers: { 'X-CSRFToken': getCookie('csrftoken') }
            })
                .then(function (res) {
                    if (!res.ok) throw new Error('Could not update favorite.');
                    return res.json();
                })
                .then(function (json) {
                    setData(function (prev) {
                        return Object.assign({}, prev, {
                            results: prev.results.map(function (r) {
                                return r.id === recipe.id ? Object.assign({}, r, { is_favorited: json.is_favorited }) : r;
                            })
                        });
                    });
                    setFavoriteBusyId(null);
                })
                .catch(function () { setFavoriteBusyId(null); });
        }

        var totalPages = Math.max(1, Math.ceil(data.count / (config.pageSize || 12)));

        return h('div', { className: 'row mb-4' },
            // Sidebar: categories + filters
            h('div', { className: 'col-md-3 mb-3' },
                h('div', { className: 'list-group mb-3' },
                    h('button', {
                        type: 'button',
                        className: 'list-group-item list-group-item-action' + (!filters.category ? ' active' : ''),
                        onClick: function () { updateFilter('category', ''); }
                    }, 'All Categories'),
                    (config.categories || []).map(function (cat) {
                        return h('button', {
                            key: cat.slug,
                            type: 'button',
                            className: 'list-group-item list-group-item-action' + (filters.category === cat.slug ? ' active' : ''),
                            onClick: function () { updateFilter('category', cat.slug); }
                        }, cat.name);
                    })
                ),

                h('label', { className: 'form-label small fw-bold' }, 'Search'),
                h('input', {
                    type: 'search',
                    className: 'form-control form-control-sm mb-3',
                    placeholder: 'Search traditional recipes...',
                    value: searchInput,
                    onChange: function (e) { setSearchInput(e.target.value); }
                }),

                h('label', { className: 'form-label small fw-bold' }, 'Difficulty'),
                h('select', {
                    className: 'form-select form-select-sm mb-3',
                    value: filters.difficulty,
                    onChange: function (e) { updateFilter('difficulty', e.target.value); }
                },
                    h('option', { value: '' }, 'All'),
                    h('option', { value: 'easy' }, 'Easy'),
                    h('option', { value: 'medium' }, 'Medium'),
                    h('option', { value: 'hard' }, 'Hard')
                ),

                h('label', { className: 'form-label small fw-bold' }, 'Cooking time'),
                h('select', {
                    className: 'form-select form-select-sm mb-3',
                    value: filters.time,
                    onChange: function (e) { updateFilter('time', e.target.value); }
                },
                    h('option', { value: '' }, 'Any'),
                    h('option', { value: 'quick' }, 'Quick (\u2264 30 min)'),
                    h('option', { value: 'medium' }, 'Medium (31\u201360 min)'),
                    h('option', { value: 'long' }, 'Long (60+ min)')
                ),

                h('label', { className: 'form-label small fw-bold' }, 'Province'),
                h('select', {
                    className: 'form-select form-select-sm mb-3',
                    value: filters.province,
                    onChange: function (e) { updateFilter('province', e.target.value); }
                },
                    h('option', { value: '' }, 'All'),
                    (config.provinces || []).map(function (p) {
                        return h('option', { key: p[0], value: p[0] }, p[1]);
                    })
                ),

                h('div', { className: 'form-check mb-1' },
                    h('input', {
                        type: 'checkbox',
                        className: 'form-check-input',
                        id: 'vegetarian-filter',
                        checked: filters.vegetarian,
                        onChange: function (e) { updateFilter('vegetarian', e.target.checked); }
                    }),
                    h('label', { className: 'form-check-label small', htmlFor: 'vegetarian-filter' }, 'Vegetarian only')
                )
            ),

            // Results
            h('div', { className: 'col-md-9' },
                error && h('p', { className: 'text-danger' }, error),
                !error && loading && h('p', { className: 'text-muted' }, 'Loading recipes\u2026'),
                !error && !loading && h('div', { className: 'row' },
                    data.results.length === 0
                        ? h('p', { className: 'text-muted' }, 'No recipes found. Try a different search or filter.')
                        : data.results.map(function (recipe) {
                            return h('div', { key: recipe.id, className: 'col-sm-6 col-lg-4 mb-4' },
                                h(RecipeCard, {
                                    recipe: recipe,
                                    onToggleFavorite: handleToggleFavorite,
                                    favoriteBusy: favoriteBusyId === recipe.id
                                })
                            );
                        })
                ),
                !error && totalPages > 1 && h('nav', null,
                    h('ul', { className: 'pagination' },
                        h('li', { className: 'page-item' + (!data.previous ? ' disabled' : '') },
                            h('button', { type: 'button', className: 'page-link', disabled: !data.previous, onClick: function () { setPage(function (p) { return Math.max(1, p - 1); }); } }, 'Previous')
                        ),
                        h('li', { className: 'page-item disabled' },
                            h('span', { className: 'page-link' }, 'Page ' + page + ' of ' + totalPages)
                        ),
                        h('li', { className: 'page-item' + (!data.next ? ' disabled' : '') },
                            h('button', { type: 'button', className: 'page-link', disabled: !data.next, onClick: function () { setPage(function (p) { return p + 1; }); } }, 'Next')
                        )
                    )
                )
            )
        );
    }

    var mountEl = document.getElementById('recipe-app');
    if (mountEl) {
        ReactDOM.createRoot(mountEl).render(h(RecipeApp));
    }
})();
