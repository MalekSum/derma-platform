from django.contrib import admin
from django.urls import path, include
from django.http import HttpResponse

def health_check(request):
    return HttpResponse("OK", status=200)

urlpatterns = [
    path('health/', health_check, name='health_check'),
    path('api/admin/', admin.site.urls),
    path('api/patients/', include('apps.patients.urls')),
    path('api/diagnostics/', include('apps.diagnostics.urls')),
]