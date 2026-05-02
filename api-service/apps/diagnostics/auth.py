"""
Backend d'authentification personnalisé qui délègue la validation JWT au service auth.
"""
import requests
import logging
from django.conf import settings
from rest_framework import authentication
from rest_framework.exceptions import AuthenticationFailed

logger = logging.getLogger(__name__)


class AuthenticatedUser:
    """
    Classe utilisateur simulée compatible avec DRF.
    """
    def __init__(self, user_data):
        for key, value in user_data.items():
            setattr(self, key, value)
        # Propriétés requises par DRF pour les permissions
        self.is_authenticated = True
        self.is_active = True
        self.is_staff = user_data.get('is_staff', False)
        self.is_superuser = user_data.get('is_superuser', False)

    def __str__(self):
        return self.email

    @property
    def is_anonymous(self):
        return False


class JWTAuthenticationFromAuthService(authentication.BaseAuthentication):
    """
    Authentification en déléguant la validation du token JWT au service d'authentification.
    """
    
    def authenticate(self, request):
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return None
        
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            raise AuthenticationFailed('Format d\'en-tête Authorization invalide. Utilisez "Bearer <token>".')
        
        token = parts[1]
        
        try:
            response = requests.get(
                f"{settings.AUTH_SERVICE_URL}users/me/",
                headers={'Authorization': f'Bearer {token}'},
                timeout=5
            )
            
            if response.status_code == 200:
                user_data = response.json()
                user = AuthenticatedUser(user_data)
                return (user, token)
            
            elif response.status_code == 401:
                raise AuthenticationFailed('Token JWT invalide ou expiré.')
            else:
                logger.error(f"Auth service returned {response.status_code}: {response.text}")
                raise AuthenticationFailed('Service d\'authentification indisponible.')
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Impossible de contacter le service auth: {e}")
            raise AuthenticationFailed('Service d\'authentification indisponible.')
    
    def authenticate_header(self, request):
        return 'Bearer realm="api"'