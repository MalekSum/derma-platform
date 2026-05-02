from django.db import models
from apps.patients.models import Patient

class Diagnostic(models.Model):
    CLASSES = [
        ('akiec', 'Actinic Keratosis'),
        ('bcc', 'Basal Cell Carcinoma'),
        ('bkl', 'Benign Keratosis'),
        ('df', 'Dermatofibroma'),
        ('mel', 'Melanoma'),
        ('nv', 'Melanocytic Nevus'),
        ('vasc', 'Vascular Lesion'),
    ]
    STATUS = [
        ('pending', 'En attente'),
        ('processing', 'En cours'),
        ('completed', 'Terminé'),
        ('validated', 'Validé par médecin'),
        ('rejected', 'Rejeté'),
    ]

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE)
    image = models.ImageField(upload_to='diagnostics/')
    gradcam_image = models.TextField(null=True, blank=True)  
    prediction = models.CharField(max_length=20, choices=CLASSES, null=True, blank=True)
    confidence = models.FloatField(null=True, blank=True)
    all_probabilities = models.JSONField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default='pending')
    medecin_comment = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)