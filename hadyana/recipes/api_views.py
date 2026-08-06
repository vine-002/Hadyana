from django.db.models import F
from rest_framework import viewsets, generics, permissions, status
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Category, Recipe, Favorite
from .permissions import IsOwnerOrReadOnly
from .serializers import (
    CategorySerializer,
    RecipeListSerializer,
    RecipeDetailSerializer,
    FavoriteSerializer,
    RegisterSerializer,
    UserSerializer,
)


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """Browse Hadyana's food categories (Sadza, Muriwo, Nyama, etc.)."""
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    lookup_field = 'slug'
    permission_classes = [permissions.AllowAny]


class RecipeViewSet(viewsets.ModelViewSet):
    """
    CRUD for recipes.

    - Anyone can list/browse/search published recipes.
    - Authenticated users can create recipes.
    - Only the recipe's author (or a staff admin) can update/delete it.

    Extra endpoints:
    - GET  /api/v1/recipes/mine/       -> the logged-in user's own recipes
    - GET  /api/v1/recipes/favorites/  -> the logged-in user's favorited recipes
    - POST /api/v1/recipes/{slug}/toggle_favorite/ -> save/unsave a recipe

    List filters:
    - ?search=            free-text search (title, description, ingredients)
    - ?category__slug=    filter by category
    - ?difficulty=        easy | medium | hard
    - ?province=          any Recipe.PROVINCE_CHOICES value
    - ?is_vegetarian=     true | false
    - ?time=              quick (<=30 min) | medium (31-60 min) | long (60+ min)
    """
    lookup_field = 'slug'
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filterset_fields = ['category__slug', 'difficulty', 'province', 'is_vegetarian']
    search_fields = ['title', 'description', 'ingredients__name']
    ordering_fields = ['created_at', 'prep_time_minutes', 'cook_time_minutes', 'title']

    def get_queryset(self):
        qs = Recipe.objects.select_related('category', 'author').prefetch_related('ingredients', 'steps')
        if self.action == 'list':
            qs = qs.filter(is_published=True)
            time_filter = self.request.query_params.get('time', '')
            if time_filter in ('quick', 'medium', 'long'):
                qs = qs.annotate(total_time=F('prep_time_minutes') + F('cook_time_minutes'))
                if time_filter == 'quick':
                    qs = qs.filter(total_time__lte=30)
                elif time_filter == 'medium':
                    qs = qs.filter(total_time__gt=30, total_time__lte=60)
                else:
                    qs = qs.filter(total_time__gt=60)
        return qs

    def get_serializer_class(self):
        if self.action == 'list':
            return RecipeListSerializer
        return RecipeDetailSerializer

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def toggle_favorite(self, request, slug=None):
        recipe = self.get_object()
        favorite, created = Favorite.objects.get_or_create(user=request.user, recipe=recipe)
        if not created:
            favorite.delete()
            return Response({'is_favorited': False}, status=status.HTTP_200_OK)
        return Response({'is_favorited': True}, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def mine(self, request):
        recipes = Recipe.objects.filter(author=request.user).select_related('category')
        page = self.paginate_queryset(recipes)
        serializer = RecipeListSerializer(page or recipes, many=True, context={'request': request})
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def favorites(self, request):
        favorites = Favorite.objects.filter(user=request.user).select_related('recipe', 'recipe__category')
        page = self.paginate_queryset(favorites)
        serializer = FavoriteSerializer(page or favorites, many=True, context={'request': request})
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)


class RegisterView(generics.CreateAPIView):
    """Sign up a new Hadyana user and return JWT tokens right away."""
    queryset = None
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response({
            'user': UserSerializer(user).data,
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        }, status=status.HTTP_201_CREATED)


class MeView(generics.RetrieveAPIView):
    """Returns the currently authenticated user's profile."""
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user
