import requests
from django.conf import settings
import logging

class AuthService:
    @staticmethod
    def login(request, email, password):
        try:
            response = requests.post(
                f"{settings.AUTH_SERVICE_URL}login/",
                json={"email": email, "password": password},
                timeout=5
            )
            if response.status_code == 200:
                data = response.json()
                request.session['access_token'] = data['access']
                request.session['refresh_token'] = data['refresh']
                user_info = AuthService.get_user_info(request)
                if user_info:
                    request.session['user_role'] = user_info.get('role')
                    request.session['user_id'] = user_info.get('id')
                    request.session['user_email'] = user_info.get('email')
                    request.session['user_first_name'] = user_info.get('first_name', '')
                    request.session['user_last_name'] = user_info.get('last_name', '')
                return True, None
            else:
                try:
                    error_detail = response.json().get('detail', '')
                    if 'active account' in error_detail.lower() or 'inactif' in error_detail.lower():
                        return False, "Ce compte a été suspendu. Veuillez contacter l'administrateur."
                except Exception:
                    pass
                return False, "Email ou mot de passe incorrect."
        except requests.exceptions.RequestException:
            return False, "Service d'authentification indisponible."

    @staticmethod
    def get_user_info(request):
        token = request.session.get('access_token')
        if not token:
            return None
        try:
            response = requests.get(
                f"{settings.AUTH_SERVICE_URL}users/me/",
                headers={'Authorization': f'Bearer {token}'},
                timeout=5
            )
            if response.status_code == 200:
                return response.json()
        except Exception:
            pass
        return None

    @staticmethod
    def register(request, data):
        try:
            response = requests.post(
                f"{settings.AUTH_SERVICE_URL}users/register/",
                json=data,
                timeout=5
            )
            if response.status_code == 201:
                user_data = response.json()
                return True, user_data.get('user_id'), None
            else:
                error = response.json()
                return False, None, error.get('email', ['Erreur inconnue'])[0]
        except requests.exceptions.RequestException:
            return False, None, "Service d'authentification indisponible."

    @staticmethod
    def logout(request):
        request.session.flush()

    @staticmethod
    def delete_user(request, user_id):
        try:
            response = requests.delete(
             f"{settings.AUTH_SERVICE_URL}users/{user_id}/",
             headers={'Authorization': f'Bearer {request.session.get("access_token")}'},
             timeout=5
           )
            return response.status_code == 204
        except Exception:
            return False    
    @staticmethod
    def get_user(request, user_id):
        try:
            response = requests.get(
                f"{settings.AUTH_SERVICE_URL}users/{user_id}/",
                headers={'Authorization': f'Bearer {request.session.get("access_token")}'},
                timeout=5
            )
            if response.status_code == 200:
                return response.json()
        except Exception:
            pass
        return {}

    @staticmethod
    def get_medecins(request):
        try:
            response = requests.get(
                f"{settings.AUTH_SERVICE_URL}users/medecins/",
                headers={'Authorization': f'Bearer {request.session.get("access_token")}'},
                timeout=5
            )
            if response.status_code == 200:
                return response.json()
        except Exception:
            pass
        return []

    @staticmethod
    def get_all_medecins(request):
        try:
            response = requests.get(
                f"{settings.AUTH_SERVICE_URL}users/all_medecins/",
                headers={'Authorization': f'Bearer {request.session.get("access_token")}'},
                timeout=5
            )
            if response.status_code == 200:
                return response.json()
        except Exception:
            pass
        return []

    @staticmethod
    def suspend_user(request, user_id):
        try:
            response = requests.post(
                f"{settings.AUTH_SERVICE_URL}users/{user_id}/suspend/",
                headers={'Authorization': f'Bearer {request.session.get("access_token")}'},
                timeout=5
            )
            return response.status_code == 200
        except Exception:
            return False

    @staticmethod
    def update_user(request, user_id, data):
        try:
            response = requests.patch(
                f"{settings.AUTH_SERVICE_URL}users/{user_id}/",
                headers={
                    'Authorization': f'Bearer {request.session.get("access_token")}',
                    'Content-Type': 'application/json'
                },
                json=data,
                timeout=5
            )
            return response.status_code == 200, response.json() if response.status_code != 200 else {}
        except Exception as e:
            return False, str(e)

class APIService:
    @staticmethod
    def _get_headers(request):
        token = request.session.get('access_token')
        if token:
            return {'Authorization': f'Bearer {token}'}
        return {}

    @staticmethod
    def _enrich_with_b64(diagnostic):
        if diagnostic and diagnostic.get('image'):
            try:
                img_url = diagnostic['image']
                internal_url = img_url.replace('localhost:9000', 'minio:9000')
                if internal_url.startswith('https://minio:9000'):
                    internal_url = internal_url.replace('https://minio:9000', 'http://minio:9000')
                resp = requests.get(internal_url, timeout=2)
                if resp.status_code == 200:
                    import base64
                    encoded = base64.b64encode(resp.content).decode('utf-8')
                    diagnostic['image_b64'] = f"data:image/jpeg;base64,{encoded}"
            except Exception:
                pass
        return diagnostic

    @staticmethod
    def get_diagnostics(request):
        try:
            response = requests.get(
                f"{settings.API_SERVICE_URL}diagnostics/",
                headers=APIService._get_headers(request),
                timeout=5
            )
            if response.status_code == 200:
                data = response.json()
                results = []
                if isinstance(data, list):
                    results = data
                elif isinstance(data, dict) and 'results' in data:
                    results = data['results']
                
                # Enrich with Base64 for robust rendering
                for d in results:
                    APIService._enrich_with_b64(d)
                return results
            return []
        except Exception:
            return []

    @staticmethod
    def upload_diagnostic(request, image_file, patient_id=None):
        try:
            headers = APIService._get_headers(request)
            headers.pop('Content-Type', None)

            files = {
                'image': (
                    image_file.name,
                    image_file,
                    image_file.content_type or 'image/jpeg'
                )
                }

        # ✅ Toujours envoyer patient_id si disponible
            data = {}
            if patient_id:
                data['patient_id'] = str(patient_id)

            logger = logging.getLogger(__name__)
            logger.info(f"upload_diagnostic → patient_id={patient_id}")

            response = requests.post(
                f"{settings.API_SERVICE_URL}diagnostics/",
                headers=headers,
                files=files,
                data=data,
                timeout=30
            )

            if response.status_code == 201:
                return True, response.json()

        # ✅ Log l'erreur détaillée
            logger.error(f"Erreur upload: {response.status_code} → {response.text}")
            try:
                return False, response.json()
            except Exception:
                return False, f"Erreur {response.status_code}"

        except requests.exceptions.ConnectionError:
            return False, "Service API indisponible."
        except requests.exceptions.Timeout:
            return False, "Délai d'attente dépassé."
        except Exception as e:
            return False, str(e)
    
    @staticmethod
    def get_patient_profile(request):
        try:
            response = requests.get(
                f"{settings.API_SERVICE_URL}patients/me/",
                headers=APIService._get_headers(request),
                timeout=5
            )
            if response.status_code == 200:
                return response.json()
        except Exception:
            pass
        return None

    @staticmethod
    def create_patient(request, user_id, medecin_id, first_name='', last_name='', sexe='', date_naissance=None, groupe_sanguin='', antecedents='', allergies=''):
        try:
            data = {
                'user_id': user_id, 
                'medecin_traitant_id': medecin_id, 
                'first_name': first_name, 
                'last_name': last_name,
                'sexe': sexe,
                'date_naissance': date_naissance,
                'groupe_sanguin': groupe_sanguin,
                'antecedents': antecedents,
                'allergies': allergies
            }
            # Remove None values
            data = {k: v for k, v in data.items() if v is not None and v != ''}
            
            headers = APIService._get_headers(request)
            response = requests.post(
                f"{settings.API_SERVICE_URL}patients/",
                headers=headers,
                json=data,
                timeout=5
            )
            return response.status_code == 201
        except Exception:
            return False

    @staticmethod
    def get_all_patients(request):
        try:
            response = requests.get(
                f"{settings.API_SERVICE_URL}patients/",
                headers=APIService._get_headers(request),
                timeout=5
            )
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    return [p for p in data if p and isinstance(p, dict)]
                elif isinstance(data, dict) and 'results' in data:
                    return [p for p in data['results'] if p and isinstance(p, dict)]
                            
            return []
        except Exception:
            return []
        
    @staticmethod
    def get_patient(request, patient_id):
        try:
            headers = APIService._get_headers(request)
            response = requests.get(
                f"{settings.API_SERVICE_URL}patients/{patient_id}/",
                headers=headers,
                timeout=5
            )
            if response.status_code == 200:
               return response.json()
        except Exception:
            pass
        return None

    @staticmethod
    def delete_patient(request, patient_id):
        try:
            headers = APIService._get_headers(request)
            response = requests.delete(
                f"{settings.API_SERVICE_URL}patients/{patient_id}/",
                headers=headers,
                timeout=5
            )
            return response.status_code == 204
        except Exception:
            return False    


    @staticmethod
    def validate_diagnostic(request, diagnostic_id):
        try:
            headers = APIService._get_headers(request)
            response = requests.post(
                f"{settings.API_SERVICE_URL}diagnostics/{diagnostic_id}/validate/",
                headers=headers,
                timeout=5
          )
            if response.status_code == 200:
                return True, None
            return False, response.text
        except Exception as e:   
            return False, str(e)


    @staticmethod
    def reject_diagnostic(request, diagnostic_id):
        try:
            headers = APIService._get_headers(request)
            response = requests.post(
                f"{settings.API_SERVICE_URL}diagnostics/{diagnostic_id}/reject/",
                headers=headers,
                timeout=5
            )
            if response.status_code == 200:
                return True, None
            return False, response.text
        except Exception as e:
            return False, str(e)    