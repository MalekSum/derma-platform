"""
Configuration de l'interface d'administration pour le modèle User.
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = (
        'email', 'username', 'role', 'is_active',
        'is_staff', 'date_joined', 'created_at'
    )
    list_filter = ('role', 'is_active', 'is_staff', 'date_joined')
    search_fields = ('email', 'username', 'first_name', 'last_name', 'telephone')
    ordering = ('-created_at',)
    
    fieldsets = UserAdmin.fieldsets + (
        ('Informations supplémentaires', {
            'fields': (
                'role', 'telephone', 'adresse', 'date_naissance',
                'specialite', 'numero_rpps'
            )
        }),
    )
    
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Informations supplémentaires', {
            'fields': ('role', 'email', 'telephone', 'adresse', 'date_naissance')
        }),
    )
    
    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if 'role' in form.base_fields:
            form.base_fields['role'].choices = [
                ('admin', 'Administrateur'),
                ('medecin', 'Médecin'),
            ]
        return form