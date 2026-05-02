from rest_framework import serializers
from .models import Patient

class PatientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Patient
        fields = [
            'id', 'user_id', 'medecin_traitant_id', 'first_name', 'last_name',
            'sexe', 'date_naissance', 'groupe_sanguin', 'antecedents', 'allergies',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']