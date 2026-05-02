from django.db import models


class Patient(models.Model):
    SEXE_CHOICES = [
        ('M', 'Masculin'),
        ('F', 'Féminin'),
    ]
    GROUPE_SANGUIN_CHOICES = [
        ('A+', 'A+'), ('A-', 'A-'),
        ('B+', 'B+'), ('B-', 'B-'),
        ('AB+', 'AB+'), ('AB-', 'AB-'),
        ('O+', 'O+'), ('O-', 'O-'),
    ]

    user_id = models.IntegerField(unique=True)
    medecin_traitant_id = models.IntegerField(null=True, blank=True)
    first_name = models.CharField(max_length=150, blank=True, default='')
    last_name = models.CharField(max_length=150, blank=True, default='')
    sexe = models.CharField(max_length=1, choices=SEXE_CHOICES, blank=True, default='')
    date_naissance = models.DateField(null=True, blank=True)
    groupe_sanguin = models.CharField(max_length=3, choices=GROUPE_SANGUIN_CHOICES, blank=True, default='')
    antecedents = models.TextField(blank=True, default='', verbose_name='Antécédents médicaux')
    allergies = models.TextField(blank=True, default='', verbose_name='Allergies connues')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Patient {self.user_id} ({self.first_name} {self.last_name})"