from rest_framework import serializers
from .models import Diagnostic


class DiagnosticSerializer(serializers.ModelSerializer):
    patient_first_name = serializers.CharField(source='patient.first_name', read_only=True)
    patient_last_name = serializers.CharField(source='patient.last_name', read_only=True)
    patient_sexe = serializers.CharField(source='patient.sexe', read_only=True)
    patient_date_naissance = serializers.DateField(source='patient.date_naissance', read_only=True)
    patient_groupe_sanguin = serializers.CharField(source='patient.groupe_sanguin', read_only=True)
    patient_antecedents = serializers.CharField(source='patient.antecedents', read_only=True)
    patient_allergies = serializers.CharField(source='patient.allergies', read_only=True)

    class Meta:
        model = Diagnostic
        fields = '__all__'
        read_only_fields = [
            'id',
            'prediction',
            'confidence',
            'status',
            'gradcam_image',
            'medecin_comment',
            'created_at',
            'updated_at',
        ]
        extra_kwargs = {
            'image': {'required': True},
            'patient': {'required': False},  # géré automatiquement dans create()
        }

    def to_representation(self, instance):
        """Transforme l'URL interne MinIO en URL accessible par le navigateur."""
        data = super().to_representation(instance)
        if instance.image:
            url = instance.image.url
            data['image'] = url.replace('http://minio:9000/', 'http://localhost:9000/')
        else:
            data['image'] = None
        return data