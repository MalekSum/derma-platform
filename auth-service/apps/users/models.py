"""
Modèle utilisateur personnalisé avec rôles (Admin, Médecin, Patient).
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Administrateur'),
        ('medecin', 'Médecin'),
        ('patient', 'Patient'),
    )
    
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='patient',
        verbose_name='Rôle'
    )
    email = models.EmailField(
        unique=True,
        verbose_name='Adresse email'
    )
    telephone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name='Téléphone'
    )
    adresse = models.TextField(
        blank=True,
        null=True,
        verbose_name='Adresse'
    )
    date_naissance = models.DateField(
        null=True,
        blank=True,
        verbose_name='Date de naissance'
    )
    
    # Champs spécifiques au médecin
    specialite = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name='Spécialité'
    )
    numero_rpps = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name='Numéro RPPS'
    )
    
    # Métadonnées
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Date de création'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Date de modification'
    )
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'role']
    
    def str(self):
        return f"{self.email} ({self.get_role_display()})"
    
    class Meta:
        db_table = 'users'
        verbose_name = 'Utilisateur'
        verbose_name_plural = 'Utilisateurs'