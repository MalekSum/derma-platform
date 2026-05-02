from django.contrib import admin
from .models import Diagnostic

@admin.register(Diagnostic)
class DiagnosticAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient', 'prediction', 'confidence', 'status', 'created_at')
    list_filter = ('status', 'prediction')