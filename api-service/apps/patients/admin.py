from django.contrib import admin
from django.utils.html import format_html
from .models import Patient

@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('id', 'user_id', 'medecin_traitant_id', 'first_name', 'last_name', 'created_at')
    list_filter = ('created_at', 'updated_at')
    search_fields = ('user_id', 'first_name', 'last_name')
    ordering = ('-created_at',)
    
    fieldsets = (
        (None, {
            'fields': ('user_id', 'medecin_traitant_id', 'first_name', 'last_name')
        }),
        ('Métadonnées', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('created_at', 'updated_at')

    def has_add_permission(self, request):
        """
        Désactive complètement l'ajout manuel de patients depuis l'admin.
        Les patients doivent être créés via l'interface médecin (frontend).
        """
        return False

    def get_readonly_fields(self, request, obj=None):
        """
        Rend les champs 'user_id' et 'medecin_traitant_id' en lecture seule
        lors de la création d'un nouveau patient (obj = None).
        Lors de la modification, ils restent modifiables pour correction éventuelle.
        """
        readonly = super().get_readonly_fields(request, obj)
        if not obj:  # Ajout d'un nouveau patient
            return readonly + ('user_id', 'medecin_traitant_id')
        return readonly

    def get_fieldsets(self, request, obj=None):
        """
        Ajoute un message d'avertissement lors de l'ajout d'un patient.
        """
        fieldsets = super().get_fieldsets(request, obj)
        if not obj:
            fieldsets = (
                (None, {
                    'fields': ('user_id', 'medecin_traitant_id', 'first_name', 'last_name'),
                    'description': format_html(
                        '<div style="background:#fff3cd; padding:10px; border-radius:5px; margin-bottom:15px;">'
                        '<strong>⚠️ Attention :</strong> La création manuelle de patients depuis '
                        'cette interface est <strong>strictement interdite</strong>. '
                        'Utilisez l\'interface médecin (<code>/dashboard/</code>) qui garantit '
                        'la cohérence avec le service d\'authentification et l\'envoi d\'emails.'
                        '</div>'
                    )
                }),
                ('Métadonnées', {
                    'fields': ('created_at', 'updated_at'),
                    'classes': ('collapse',)
                }),
            )
        return fieldsets