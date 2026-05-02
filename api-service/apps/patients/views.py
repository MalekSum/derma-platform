"""
Vues pour la gestion des patients.
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import Patient
from .serializers import PatientSerializer


class PatientViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour la gestion des profils patients.
    """
    serializer_class = PatientSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'put', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        user = self.request.user
        if getattr(user, 'role', None) == 'admin':
            return Patient.objects.all().order_by('-created_at')
        if getattr(user, 'role', None) == 'medecin':
            return Patient.objects.filter(medecin_traitant_id=user.id).order_by('-created_at')
        return Patient.objects.filter(user_id=user.id).order_by('-created_at')

    def perform_create(self, serializer):
        user = self.request.user
        user_id = self.request.data.get('user_id', user.id)
        medecin_id = self.request.data.get('medecin_traitant_id', user.id if getattr(user, 'role', None) == 'medecin' else None)
        first_name = self.request.data.get('first_name', '')
        last_name = self.request.data.get('last_name', '')

        print("=== PERFORM_CREATE API-SERVICE ===")
        print("user_id:", user_id)
        print("medecin_id:", medecin_id)
        print("first_name:", first_name)
        print("last_name:", last_name)
        print("request.user.id:", user.id)
        print("request.user.role:", getattr(user, 'role', None))

        serializer.save(user_id=user_id, medecin_traitant_id=medecin_id, first_name=self.request.data.get('first_name', ''), last_name=self.request.data.get('last_name', ''))

    @action(detail=False, methods=['get', 'put', 'patch'])
    def me(self, request):
        user = request.user
        try:
            patient = Patient.objects.get(user_id=user.id)
        except Patient.DoesNotExist:
            return Response({'error': 'Profil patient non trouvé.'}, status=status.HTTP_404_NOT_FOUND)

        if request.method == 'GET':
            serializer = self.get_serializer(patient)
            return Response(serializer.data)

        serializer = self.get_serializer(patient, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def assigner_medecin(self, request, pk=None):
        user = request.user
        patient = self.get_object()
        if patient.user_id != user.id:
            return Response({'error': 'Vous ne pouvez modifier que votre propre profil.'}, status=status.HTTP_403_FORBIDDEN)

        medecin_id = request.data.get('medecin_id')
        if not medecin_id:
            return Response({'error': 'medecin_id est requis.'}, status=status.HTTP_400_BAD_REQUEST)

        patient.medecin_traitant_id = medecin_id
        patient.save(update_fields=['medecin_traitant_id'])
        return Response({'status': 'Médecin traitant assigné avec succès.'})

    @action(detail=False, methods=['get'])
    def mes_patients(self, request):
        user = request.user
        if getattr(user, 'role', None) != 'medecin':
            return Response({'error': 'Accès réservé aux médecins.'}, status=status.HTTP_403_FORBIDDEN)

        patients = Patient.objects.filter(medecin_traitant_id=user.id)
        serializer = self.get_serializer(patients, many=True)
        return Response({'count': patients.count(), 'results': serializer.data})