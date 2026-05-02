"""
Vues pour la gestion des diagnostics dermatologiques.
"""
import os
import logging
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from .models import Diagnostic
from .serializers import DiagnosticSerializer
from .tasks import process_diagnostic_task
from apps.patients.models import Patient

logger = logging.getLogger(__name__)

INTERNAL_SECRET = os.environ.get('INTERNAL_SECRET', 'internal-secret-key-derma-2024')


def is_internal(request):
    """Autoriser worker (secret) OU utilisateur authentifié"""
    # Worker via secret
    secret = request.headers.get('X-Internal-Secret', '')
    if secret == INTERNAL_SECRET:
        return True
    # ✅ Médecin/user authentifié
    user = getattr(request, 'user', None)
    if user and user.is_authenticated:
        return True
    return False


class DiagnosticViewSet(viewsets.ModelViewSet):
    serializer_class = DiagnosticSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        user = self.request.user
        if getattr(user, 'role', None) == 'admin':
            return Diagnostic.objects.all().select_related('patient').order_by('-created_at')
        if getattr(user, 'role', None) == 'medecin':
            return Diagnostic.objects.filter(
                patient__medecin_traitant_id=user.id
            ).select_related('patient').order_by('-created_at')
        return Diagnostic.objects.filter(
            patient__user_id=user.id
        ).select_related('patient').order_by('-created_at')

    def create(self, request, *args, **kwargs):
        user = request.user

        logger.info(f"=== CREATE DIAGNOSTIC ===")
        logger.info(f"User: {user.id} | Role: {getattr(user, 'role', None)}")
        logger.info(f"DATA: {request.data}")
        logger.info(f"FILES: {request.FILES}")

        # --- Déterminer le patient ---
        patient_id = request.data.get('patient_id') or request.data.get('patient')

        if patient_id:
            try:
                patient = Patient.objects.get(id=patient_id)
            except Patient.DoesNotExist:
                return Response(
                    {'error': f'Patient {patient_id} introuvable.'},
                    status=status.HTTP_404_NOT_FOUND
                )
        else:
            patient, created = Patient.objects.get_or_create(
                user_id=user.id,
                defaults={'user_id': user.id}
            )
            if created:
                logger.info(f"Nouveau profil patient créé pour user {user.id}")

        # --- Vérifier l'image ---
        if 'image' not in request.FILES:
            return Response(
                {'error': 'Une image est requise.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # --- Créer le diagnostic ---
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.error(f"Erreurs serializer: {serializer.errors}")
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        diagnostic = serializer.save(patient=patient, status='pending')
        logger.info(f"Diagnostic créé: ID={diagnostic.id}")

        # ✅ Construire l'URL interne de l'image pour le worker
        raw_url = diagnostic.image.url
        
        logger.info(f"Raw Image URL: {raw_url}")
        if raw_url.startswith('http://') or raw_url.startswith('https://'):
            image_url = raw_url.replace(
                'http://localhost:9000',
                'http://minio:9000'
            ).replace(
                'http://minio:9000',
                'http://minio:9000'
            )
        else:
            image_url = f"http://api-service:8000{raw_url}"
        logger.info(f"Image URL pour worker: {image_url}")    



        # --- Lancer la tâche Celery ---
        try:
            process_diagnostic_task.delay(
                diagnostic.id,
                image_url        # ✅ Passer l'URL directement
            )
            logger.info(f"Tâche Celery lancée: diagnostic={diagnostic.id}")
        except Exception as e:
            logger.error(f"Erreur Celery (non bloquant): {e}")

        return Response(
            self.get_serializer(diagnostic).data,
            status=status.HTTP_201_CREATED
        )

    def perform_create(self, serializer):
        pass

    @action(
        detail=True,
        methods=['patch'],
        permission_classes=[AllowAny],  # ✅ AllowAny + vérification secret
        url_path='update_result'
    )
    def update_result(self, request, pk=None):
        """Endpoint interne worker + commentaire médecin"""
        if not is_internal(request):
            return Response(
                {'error': 'Accès non autorisé'},
                status=status.HTTP_403_FORBIDDEN
            )
        try:
            diagnostic = Diagnostic.objects.get(id=pk)
        except Diagnostic.DoesNotExist:
            return Response(
                {'error': 'Diagnostic introuvable'},
                status=status.HTTP_404_NOT_FOUND
            )

        # ✅ Mettre à jour uniquement les champs fournis
        fields_to_update = []

        if 'prediction' in request.data:
            diagnostic.prediction = request.data.get('prediction')
            fields_to_update.append('prediction')

        if 'confidence' in request.data:
            diagnostic.confidence = request.data.get('confidence')
            fields_to_update.append('confidence')

        if 'status' in request.data:
            diagnostic.status = request.data.get('status')
            fields_to_update.append('status')

        if 'all_probabilities' in request.data:
            diagnostic.all_probabilities = request.data.get('all_probabilities')
            fields_to_update.append('all_probabilities')

        if 'medecin_comment' in request.data:
            diagnostic.medecin_comment = request.data.get('medecin_comment')
            fields_to_update.append('medecin_comment')
        if 'gradcam_image' in request.data:
            diagnostic.gradcam_image = request.data.get('gradcam_image')
            fields_to_update.append('gradcam_image')

        if fields_to_update:
            diagnostic.save(update_fields=fields_to_update)

        return Response({
            'status':        'updated',
            'diagnostic_id': diagnostic.id,
        }, status=status.HTTP_200_OK)
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def validate(self, request, pk=None):
        user = request.user
        if getattr(user, 'role', None) != 'medecin':
            return Response(
                {'error': 'Seul un médecin peut valider un diagnostic.'},
                status=status.HTTP_403_FORBIDDEN
            )
        diagnostic = self.get_object()
        diagnostic.status = 'validated'
        diagnostic.medecin_comment = request.data.get('comment', '')
        diagnostic.save(update_fields=['status', 'medecin_comment'])
        return Response({'status': 'validated'})

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        user = request.user
        if getattr(user, 'role', None) != 'medecin':
            return Response(
                {'error': 'Seul un médecin peut rejeter un diagnostic.'},
                status=status.HTTP_403_FORBIDDEN
            )
        diagnostic = self.get_object()
        diagnostic.status = 'rejected'
        diagnostic.medecin_comment = request.data.get('comment', '')
        diagnostic.save(update_fields=['status', 'medecin_comment'])
        return Response({'status': 'rejected'})

    @action(detail=False, methods=['get'])
    def status_count(self, request):
        queryset = self.get_queryset()
        return Response({
            'pending':   queryset.filter(status='pending').count(),
            'completed': queryset.filter(status='completed').count(),
            'validated': queryset.filter(status='validated').count(),
            'rejected':  queryset.filter(status='rejected').count(),
            'total':     queryset.count(),
        })