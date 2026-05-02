from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import DiagnosticViewSet

router = DefaultRouter()
router.register(r'', DiagnosticViewSet, basename='diagnostics')  

urlpatterns = [
    path('', include(router.urls)),
]