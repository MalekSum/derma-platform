"""
Sérialiseurs pour le modèle User.
"""
from rest_framework import serializers
from django.contrib.auth.hashers import make_password
from .models import User


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'password', 'role',
            'first_name', 'last_name', 'telephone', 'adresse',
            'date_naissance', 'specialite', 'numero_rpps',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def create(self, validated_data):
        validated_data['password'] = make_password(validated_data['password'])
        return super().create(validated_data)
    
    def update(self, instance, validated_data):
        if 'password' in validated_data:
            validated_data['password'] = make_password(validated_data['password'])
        return super().update(instance, validated_data)


class UserProfileSerializer(serializers.ModelSerializer):
    """Sérialiseur léger pour le profil utilisateur (sans données sensibles)."""
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'role', 'first_name', 'last_name',
            'telephone', 'adresse', 'date_naissance', 'specialite'
        ]
        read_only_fields = ['id', 'email', 'role']