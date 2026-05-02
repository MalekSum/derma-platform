from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('upload/', views.upload_view, name='upload'),
    path('result/', views.result_view, name='result'),
    path('result/<int:diagnostic_id>/', views.result_view, name='result'),
    path('health/', views.health_check, name='health_check'),
    path('patient/<int:patient_id>/', views.patient_detail, name='patient_detail'),
    path('patient/<int:patient_id>/delete/', views.delete_patient, name='delete_patient'),
    path('diagnostic/<int:diagnostic_id>/validate/', views.validate_diagnostic, name='validate_diagnostic'),
    path('diagnostic/<int:diagnostic_id>/reject/', views.reject_diagnostic, name='reject_diagnostic'),
    path('diagnostic/<int:diagnostic_id>/download/', views.download_diagnostic, name='download_diagnostic'),
]