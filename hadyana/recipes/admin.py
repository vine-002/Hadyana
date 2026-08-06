from django.contrib import admin
from .models import Category, Recipe, Ingredient, Step, Favorite


class IngredientInline(admin.TabularInline):
    model = Ingredient
    extra = 1


class StepInline(admin.TabularInline):
    model = Step
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'author', 'difficulty', 'province', 'is_vegetarian', 'is_published', 'created_at')
    list_filter = ('category', 'difficulty', 'province', 'is_vegetarian', 'is_published')
    search_fields = ('title', 'description', 'author__username')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [IngredientInline, StepInline]


admin.site.register(Favorite)
