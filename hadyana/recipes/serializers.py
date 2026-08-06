from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Category, Recipe, Ingredient, Step, Favorite


class CategorySerializer(serializers.ModelSerializer):
    recipe_count = serializers.IntegerField(source='recipes.count', read_only=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description', 'recipe_count']


class IngredientSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(required=False)

    class Meta:
        model = Ingredient
        fields = ['id', 'quantity', 'name', 'order']


class StepSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(required=False)

    class Meta:
        model = Step
        fields = ['id', 'order', 'instruction']


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username']


class RecipeListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for list/browse endpoints."""
    author = AuthorSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    is_favorited = serializers.SerializerMethodField()
    province_display = serializers.CharField(source='get_province_display', read_only=True)
    difficulty_display = serializers.CharField(source='get_difficulty_display', read_only=True)

    class Meta:
        model = Recipe
        fields = [
            'id', 'title', 'slug', 'author', 'category', 'description',
            'image', 'difficulty', 'difficulty_display', 'province',
            'province_display', 'is_vegetarian', 'prep_time_minutes',
            'cook_time_minutes', 'total_time_minutes', 'servings',
            'created_at', 'is_favorited',
        ]

    def get_is_favorited(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return Favorite.objects.filter(user=request.user, recipe=obj).exists()


class RecipeDetailSerializer(serializers.ModelSerializer):
    """Full serializer with nested, writable ingredients and steps."""
    author = AuthorSerializer(read_only=True)
    category = serializers.SlugRelatedField(slug_field='slug', queryset=Category.objects.all())
    category_detail = CategorySerializer(source='category', read_only=True)
    ingredients = IngredientSerializer(many=True, required=False)
    steps = StepSerializer(many=True, required=False)
    is_favorited = serializers.SerializerMethodField()

    class Meta:
        model = Recipe
        fields = [
            'id', 'title', 'slug', 'author', 'category', 'category_detail',
            'description', 'image', 'origin_note', 'prep_time_minutes',
            'cook_time_minutes', 'total_time_minutes', 'servings', 'difficulty',
            'is_published', 'created_at', 'updated_at', 'ingredients', 'steps',
            'is_favorited',
        ]
        read_only_fields = ['slug', 'author']

    def get_is_favorited(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return Favorite.objects.filter(user=request.user, recipe=obj).exists()

    def create(self, validated_data):
        ingredients_data = validated_data.pop('ingredients', [])
        steps_data = validated_data.pop('steps', [])
        recipe = Recipe.objects.create(**validated_data)
        for ingredient_data in ingredients_data:
            ingredient_data.pop('id', None)
            Ingredient.objects.create(recipe=recipe, **ingredient_data)
        for step_data in steps_data:
            step_data.pop('id', None)
            Step.objects.create(recipe=recipe, **step_data)
        return recipe

    def update(self, instance, validated_data):
        ingredients_data = validated_data.pop('ingredients', None)
        steps_data = validated_data.pop('steps', None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if ingredients_data is not None:
            instance.ingredients.all().delete()
            for ingredient_data in ingredients_data:
                ingredient_data.pop('id', None)
                Ingredient.objects.create(recipe=instance, **ingredient_data)

        if steps_data is not None:
            instance.steps.all().delete()
            for step_data in steps_data:
                step_data.pop('id', None)
                Step.objects.create(recipe=instance, **step_data)

        return instance


class FavoriteSerializer(serializers.ModelSerializer):
    recipe = RecipeListSerializer(read_only=True)

    class Meta:
        model = Favorite
        fields = ['id', 'recipe', 'created_at']


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password2']

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({'password': "Passwords didn't match."})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
        )
        return user


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'date_joined']
