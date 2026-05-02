"""
Configuration des URLs de l'application users.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import UserViewSet, CustomTokenObtainPairView, health_check

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='users')

urlpatterns = [
    # Health check (pour Docker et Traefik)
    path('health/', health_check, name='health_check'),
    
    # Authentification JWT
    path('login/', CustomTokenObtainPairView.as_view(), name='login'),      # ✅ Plus clair pour le frontend
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # Routes du ViewSet (users/, users/register/, users/me/, users/medecins/)
    path('', include(router.urls)),
]