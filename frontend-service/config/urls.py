# from django.urls import path
# from django.http import HttpResponse

# def home(request):
#     return HttpResponse("<h1>🩺 DermaDiag Platform is Running!</h1>")

# def health_check(request):
#     return HttpResponse("OK")

# urlpatterns = [
#     path('', home, name='home'),
#     path('health/', health_check, name='health_check'),
# ]
# frontend-service/config/urls.py
from django.urls import path, include

urlpatterns = [
    path('', include('ui_app.urls')),
]