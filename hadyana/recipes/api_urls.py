from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from . import api_views

router = DefaultRouter()
router.register('categories', api_views.CategoryViewSet, basename='category')
router.register('recipes', api_views.RecipeViewSet, basename='recipe')

urlpatterns = [
    path('auth/register/', api_views.RegisterView.as_view(), name='api_register'),
    path('auth/login/', TokenObtainPairView.as_view(), name='api_login'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='api_token_refresh'),
    path('auth/me/', api_views.MeView.as_view(), name='api_me'),
    path('', include(router.urls)),
]
