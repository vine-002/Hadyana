from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('recipes/', views.recipe_list, name='recipe_list'),
    path('recipes/category/<slug:slug>/', views.recipe_list, name='recipe_list_by_category'),
    path('recipes/new/', views.recipe_create, name='recipe_create'),
    path('recipes/<slug:slug>/', views.recipe_detail, name='recipe_detail'),
    path('recipes/<slug:slug>/edit/', views.recipe_update, name='recipe_update'),
    path('recipes/<slug:slug>/delete/', views.recipe_delete, name='recipe_delete'),
    path('recipes/<slug:slug>/favorite/', views.toggle_favorite, name='toggle_favorite'),
    path('recipes/<slug:slug>/report/', views.report_recipe, name='report_recipe'),

    path('my-recipes/', views.my_recipes, name='my_recipes'),
    path('my-favorites/', views.favorites_list, name='favorites_list'),

    path('notifications/', views.notifications_list, name='notifications_list'),
    path('notifications/<int:pk>/read/', views.mark_notification_read, name='mark_notification_read'),

    path('moderation/', views.moderation_queue, name='moderation_queue'),
    path('moderation/reports/<int:pk>/resolve/', views.resolve_report_view, name='resolve_report'),
    path('moderation/reports/<int:pk>/remove-recipe/', views.remove_reported_recipe, name='remove_reported_recipe'),

    path('signup/', views.signup, name='signup'),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
]
