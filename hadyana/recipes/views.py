from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import SignUpForm, RecipeForm, IngredientFormSet, StepFormSet, ReportForm
from .models import Category, Recipe, Favorite, Report, Notification
from .notifications import create_report, resolve_report, user_can_report


def about(request):
    return render(request, 'recipes/about.html')


def home(request):
    categories = []
    latest_recipes = []
    recipe_of_week = None
    if request.user.is_authenticated:
        categories = Category.objects.all()
        latest_recipes = list(
            Recipe.objects.filter(is_published=True).select_related('category', 'author')[:6]
        )

        favorited_ids = set(
            Favorite.objects.filter(user=request.user).values_list('recipe_id', flat=True)
        )
        for recipe in latest_recipes:
            recipe.is_favorited = recipe.id in favorited_ids

        # "Recipe of the week" = most-favorited published recipe, falling
        # back to the newest one if nothing has been favorited yet.
        recipe_of_week = (
            Recipe.objects.filter(is_published=True)
            .select_related('category', 'author')
            .annotate(favorite_count=Count('favorited_by'))
            .order_by('-favorite_count', '-created_at')
            .first()
        )
        if recipe_of_week:
            recipe_of_week.is_favorited = recipe_of_week.id in favorited_ids

    return render(request, 'recipes/home.html', {
        'categories': categories,
        'latest_recipes': latest_recipes,
        'recipe_of_week': recipe_of_week,
    })


@login_required
def recipe_list(request, slug=None):
    """
    Renders the recipe browse page. Filtering, search, and pagination all
    happen client-side via the React widget (recipe-search.js) hitting the
    /api/v1/recipes/ endpoint live, so this view just sets up the initial
    config for that widget.
    """
    category = None
    if slug:
        category = get_object_or_404(Category, slug=slug)

    query = request.GET.get('q', '').strip()

    recipe_app_config = {
        'recipesUrl': '/api/v1/recipes/',
        'isAuthenticated': request.user.is_authenticated,
        'pageSize': 12,
        'initialQuery': query,
        'initialCategory': category.slug if category else '',
        'categories': [{'slug': cat.slug, 'name': cat.name} for cat in Category.objects.all()],
        'provinces': list(Recipe.PROVINCE_CHOICES),
    }

    return render(request, 'recipes/recipe_list.html', {
        'category': category,
        'query': query,
        'recipe_app_config': recipe_app_config,
    })


@login_required
def recipe_detail(request, slug):
    recipe = get_object_or_404(Recipe.objects.select_related('category', 'author'), slug=slug)
    is_favorited = False
    if request.user.is_authenticated:
        is_favorited = Favorite.objects.filter(user=request.user, recipe=recipe).exists()

    open_reports = recipe.reports.filter(status__in=[Report.STATUS_OPEN, Report.STATUS_ESCALATED])
    show_flags_to = request.user.is_authenticated and (request.user == recipe.author or request.user.is_staff)

    return render(request, 'recipes/recipe_detail.html', {
        'recipe': recipe,
        'is_favorited': is_favorited,
        'open_reports': open_reports if show_flags_to else None,
        'can_report': user_can_report(recipe, request.user),
    })


@login_required
def report_recipe(request, slug):
    recipe = get_object_or_404(Recipe, slug=slug)

    if not user_can_report(recipe, request.user):
        if recipe.author_id == request.user.id:
            messages.error(request, "You can't report your own recipe — just edit it directly.")
        else:
            messages.info(request, "You've already reported this recipe. The author has been notified.")
        return redirect('recipe_detail', slug=recipe.slug)

    if request.method == 'POST':
        form = ReportForm(request.POST)
        if form.is_valid():
            create_report(
                recipe=recipe,
                reported_by=request.user,
                reason=form.cleaned_data['reason'],
                details=form.cleaned_data['details'],
            )
            messages.success(
                request,
                f'Thanks — "{recipe.title}" has been flagged and the author notified so they can fix it.'
            )
            return redirect('recipe_detail', slug=recipe.slug)
    else:
        form = ReportForm()

    return render(request, 'recipes/report_recipe.html', {'form': form, 'recipe': recipe})


@login_required
def notifications_list(request):
    notifications = request.user.notifications.all()
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return render(request, 'recipes/notifications.html', {'notifications': notifications})


@login_required
def mark_notification_read(request, pk):
    notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
    notification.is_read = True
    notification.save(update_fields=['is_read'])
    return redirect('notifications_list')


def _staff_check(user):
    return user.is_authenticated and user.is_staff


@user_passes_test(_staff_check)
def moderation_queue(request):
    reports = Report.objects.filter(
        status__in=[Report.STATUS_OPEN, Report.STATUS_ESCALATED]
    ).select_related('recipe', 'reported_by', 'recipe__author').order_by('-status', 'created_at')
    return render(request, 'recipes/moderation_queue.html', {'reports': reports})


@user_passes_test(_staff_check)
def resolve_report_view(request, pk):
    report = get_object_or_404(Report, pk=pk)
    if request.method == 'POST':
        resolve_report(report, resolved_by=request.user, note='A staff member reviewed it.')
        messages.success(request, f'Report on "{report.recipe.title}" marked resolved.')
    return redirect('moderation_queue')


@user_passes_test(_staff_check)
def remove_reported_recipe(request, pk):
    report = get_object_or_404(Report, pk=pk)
    if request.method == 'POST':
        recipe_title = report.recipe.title
        report.recipe.is_published = False
        report.recipe.save(update_fields=['is_published'])
        resolve_report(report, resolved_by=request.user, note='Staff unpublished the recipe.')
        messages.success(request, f'"{recipe_title}" was unpublished and the report resolved.')
    return redirect('moderation_queue')


def _save_ordered_formset(formset):
    """Save an Ingredient/Step formset, numbering `order` by the position
    each filled-in form was submitted in (1, 2, 3, ...) instead of a
    user-entered number. Deleted and completely blank extra forms are skipped."""
    fk_name = formset.fk.name
    order = 1
    for form in formset.forms:
        if form in formset.deleted_forms:
            if form.instance.pk:
                form.instance.delete()
            continue
        if not form.has_changed() and not form.instance.pk:
            continue  # unused blank "extra" row
        instance = form.save(commit=False)
        setattr(instance, fk_name, formset.instance)
        instance.order = order
        instance.save()
        order += 1


@login_required
def recipe_create(request):
    if request.method == 'POST':
        form = RecipeForm(request.POST, request.FILES)
        if form.is_valid():
            recipe = form.save(commit=False)
            recipe.author = request.user
            recipe.save()
            ingredient_formset = IngredientFormSet(request.POST, instance=recipe)
            step_formset = StepFormSet(request.POST, instance=recipe)
            if ingredient_formset.is_valid() and step_formset.is_valid():
                _save_ordered_formset(ingredient_formset)
                _save_ordered_formset(step_formset)
                messages.success(request, f'"{recipe.title}" was added to Hadyana.')
                return redirect('recipe_detail', slug=recipe.slug)
            else:
                recipe.delete()
        else:
            ingredient_formset = IngredientFormSet(request.POST)
            step_formset = StepFormSet(request.POST)
    else:
        form = RecipeForm()
        ingredient_formset = IngredientFormSet()
        step_formset = StepFormSet()

    return render(request, 'recipes/recipe_form.html', {
        'form': form,
        'ingredient_formset': ingredient_formset,
        'step_formset': step_formset,
        'is_edit': False,
    })


@login_required
def recipe_update(request, slug):
    recipe = get_object_or_404(Recipe, slug=slug)
    if recipe.author != request.user and not request.user.is_staff:
        messages.error(request, "You can only edit your own recipes.")
        return redirect('recipe_detail', slug=recipe.slug)

    if request.method == 'POST':
        form = RecipeForm(request.POST, request.FILES, instance=recipe)
        ingredient_formset = IngredientFormSet(request.POST, instance=recipe)
        step_formset = StepFormSet(request.POST, instance=recipe)
        if form.is_valid() and ingredient_formset.is_valid() and step_formset.is_valid():
            form.save()
            _save_ordered_formset(ingredient_formset)
            _save_ordered_formset(step_formset)
            messages.success(request, f'"{recipe.title}" was updated.')
            return redirect('recipe_detail', slug=recipe.slug)
    else:
        form = RecipeForm(instance=recipe)
        ingredient_formset = IngredientFormSet(instance=recipe)
        step_formset = StepFormSet(instance=recipe)

    return render(request, 'recipes/recipe_form.html', {
        'form': form,
        'ingredient_formset': ingredient_formset,
        'step_formset': step_formset,
        'is_edit': True,
        'recipe': recipe,
    })


@login_required
def recipe_delete(request, slug):
    recipe = get_object_or_404(Recipe, slug=slug)
    if recipe.author != request.user and not request.user.is_staff:
        messages.error(request, "You can only delete your own recipes.")
        return redirect('recipe_detail', slug=recipe.slug)

    if request.method == 'POST':
        title = recipe.title
        recipe.delete()
        messages.success(request, f'"{title}" was removed from Hadyana.')
        return redirect('my_recipes')

    return render(request, 'recipes/recipe_confirm_delete.html', {'recipe': recipe})


@login_required
def my_recipes(request):
    recipes = list(Recipe.objects.filter(author=request.user).select_related('category'))
    favorited_ids = set(
        Favorite.objects.filter(user=request.user).values_list('recipe_id', flat=True)
    )
    for recipe in recipes:
        recipe.is_favorited = recipe.id in favorited_ids
    return render(request, 'recipes/my_recipes.html', {'recipes': recipes})


@login_required
def favorites_list(request):
    favorites = Favorite.objects.filter(user=request.user).select_related('recipe', 'recipe__category')
    for favorite in favorites:
        favorite.recipe.is_favorited = True
    return render(request, 'recipes/favorites.html', {'favorites': favorites})


@login_required
def toggle_favorite(request, slug):
    recipe = get_object_or_404(Recipe, slug=slug)
    favorite, created = Favorite.objects.get_or_create(user=request.user, recipe=recipe)
    if not created:
        favorite.delete()
        is_favorited = False
    else:
        is_favorited = True

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'is_favorited': is_favorited})

    next_url = request.POST.get('next') or request.GET.get('next')
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)

    return redirect('recipe_detail', slug=recipe.slug)


def signup(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome to Hadyana, {user.username}!')
            return redirect('home')
    else:
        form = SignUpForm()
    return render(request, 'registration/signup.html', {'form': form})
