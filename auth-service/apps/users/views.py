"""
Vues pour l'API d'authentification.
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView
from django.http import HttpResponse
from django.core.mail import send_mail
from django.conf import settings

from .models import User
from .serializers import UserSerializer, UserProfileSerializer


def health_check(request):
    """Point de terminaison pour le healthcheck Docker."""
    return HttpResponse("OK", status=200)


def send_welcome_email(user_email, user_password):
    """Envoie un email de bienvenue avec les identifiants de connexion."""
    subject = 'Bienvenue sur DermaDiag'
    message = f"""
Bonjour,

Votre compte sur la Plateforme de Diagnostic Dermatologique a été créé avec succès.

Voici vos identifiants de connexion :
Email : {user_email}
Mot de passe temporaire : {user_password}

Cordialement,
L'équipe DermaDiag
    """
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [user_email],
        fail_silently=False,
    )


class CustomTokenObtainPairView(TokenObtainPairView):
    """Vue personnalisée pour l'obtention du token JWT."""
    permission_classes = [AllowAny]


class UserViewSet(viewsets.ModelViewSet):
    """ViewSet pour la gestion des utilisateurs."""
    queryset = User.objects.all()
    serializer_class = UserSerializer

    def get_permissions(self):
        """Les inscriptions sont publiques, le reste nécessite une authentification."""
        if self.action in ['create', 'register']:
            return [AllowAny()]
        if self.action == 'destroy':
            return [IsAuthenticated()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        """Utilise un sérialiseur léger pour le profil."""
        if self.action in ['me', 'update_profile']:
            return UserProfileSerializer
        return UserSerializer

    @action(detail=False, methods=['get', 'put', 'patch'])
    def me(self, request):
        """Récupère ou met à jour le profil de l'utilisateur connecté."""
        user = request.user
        if request.method == 'GET':
            serializer = self.get_serializer(user)
            return Response(serializer.data)
        else:
            serializer = self.get_serializer(user, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def register(self, request):
        """Inscription d'un nouveau patient (public)."""
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            # Envoyer l'email de bienvenue avec le mot de passe en clair
            password = request.data.get('password')
            if password:
                send_welcome_email(user.email, password)
            return Response({
                'message': 'Utilisateur créé avec succès.',
                'user_id': user.id,
                'email': user.email
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'])
    def medecins(self, request):
        """Liste tous les médecins actifs."""
        medecins = User.objects.filter(role='medecin', is_active=True)
        serializer = UserProfileSerializer(medecins, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def all_medecins(self, request):
        """Liste TOUS les médecins (y compris suspendus) pour l'admin."""
        if request.user.role != 'admin':
            return Response({'error': 'Non autorisé'}, status=status.HTTP_403_FORBIDDEN)
        medecins = User.objects.filter(role='medecin')
        # On ajoute is_active au serializer
        data = []
        for m in medecins:
            s_data = UserProfileSerializer(m).data
            s_data['is_active'] = m.is_active
            data.append(s_data)
        return Response(data)

    @action(detail=True, methods=['post'])
    def suspend(self, request, pk=None):
        """Suspendre ou réactiver un utilisateur (réservé admin)."""
        if request.user.role != 'admin':
            return Response({'error': 'Non autorisé'}, status=status.HTTP_403_FORBIDDEN)
        user = self.get_object()
        user.is_active = not user.is_active
        user.save()
        return Response({'status': 'suspendu' if not user.is_active else 'actif'})