from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import PatientViewSet

router = DefaultRouter()
router.register(r'', PatientViewSet, basename='patients') 

urlpatterns = [
    path('me/', PatientViewSet.as_view({'get': 'me', 'put': 'me', 'patch': 'me'}), name='patient-me'),
    path('', include(router.urls)),
]