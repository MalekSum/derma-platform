"""
Configuration des URLs principales du service d'authentification.
"""
from django.contrib import admin
from django.urls import path, include
from django.http import HttpResponse

def health_check(request):
    return HttpResponse("OK", status=200)

urlpatterns = [
    path('health/', health_check, name='health_check'),
    path('auth/admin/', admin.site.urls),
    path('auth/', include('apps.users.urls')),
]