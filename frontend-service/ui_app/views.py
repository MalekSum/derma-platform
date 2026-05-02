from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import HttpResponse
from django.conf import settings
from django.views.decorators.cache import never_cache
import requests
import json
import logging

from .services import AuthService, APIService

logger = logging.getLogger(__name__)


@never_cache
def home(request):
    if request.session.get('access_token'):
        return redirect('dashboard')
    return render(request, 'home.html')


def health_check(request):
    return HttpResponse("OK")


@never_cache
def login_view(request):
    if request.session.get('access_token'):
        return redirect('dashboard')
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        success, error = AuthService.login(request, email, password)
        if success:
            return redirect('dashboard')
        else:
            messages.error(request, error)
    return render(request, 'login.html')


def dashboard(request):
    if not request.session.get('access_token'):
        return redirect('login')

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create_patient' and request.session.get('user_role') == 'medecin':
            patient_data = {
                'email': request.POST.get('email'),
                'username': request.POST.get('username'),
                'password': request.POST.get('password'),
                'first_name': request.POST.get('first_name'),
                'last_name': request.POST.get('last_name'),
                'telephone': request.POST.get('telephone'),
                'role': 'patient'
            }
            success, user_id, error = AuthService.register(request, patient_data)
            if success:
                APIService.create_patient(
                    request,
                    user_id,
                    first_name=patient_data['first_name'],
                    last_name=patient_data['last_name'],
                    sexe=request.POST.get('sexe', ''),
                    date_naissance=request.POST.get('date_naissance') or None,
                    groupe_sanguin=request.POST.get('groupe_sanguin', ''),
                    antecedents=request.POST.get('antecedents', ''),
                    allergies=request.POST.get('allergies', ''),
                    medecin_id=request.session.get('user_id')
                )
                messages.success(request, "Patient créé et associé à vous avec succès.")
            else:
                messages.error(request, f"Erreur: {error}")
                
        elif action == 'create_medecin' and request.session.get('user_role') == 'admin':
            medecin_data = {
                'email': request.POST.get('email'),
                'username': request.POST.get('username'),
                'password': request.POST.get('password'),
                'first_name': request.POST.get('first_name'),
                'last_name': request.POST.get('last_name'),
                'telephone': request.POST.get('telephone'),
                'specialite': request.POST.get('specialite'),
                'numero_rpps': request.POST.get('numero_rpps'),
                'role': 'medecin'
            }
            success, user_id, error = AuthService.register(request, medecin_data)
            if success:
                messages.success(request, "Médecin créé avec succès.")
            else:
                messages.error(request, f"Erreur: {error}")

        elif action == 'update_profile' and request.session.get('user_role') == 'medecin':
            user_id = request.session.get('user_id')
            update_data = {
                'telephone': request.POST.get('telephone', ''),
                'specialite': request.POST.get('specialite', ''),
                'email': request.POST.get('email', '')
            }
            # Remove empty fields so we don't overwrite with empty
            update_data = {k: v for k, v in update_data.items() if v}
            
            success, error_data = AuthService.update_user(request, user_id, update_data)
            if success:
                messages.success(request, "Profil mis à jour avec succès.")
                # Mettre à jour la session si l'email change
                if 'email' in update_data:
                    request.session['user_email'] = update_data['email']
            else:
                messages.error(request, f"Erreur lors de la mise à jour : {error_data}")
            
        elif action == 'create_admin' and request.session.get('user_role') == 'admin':
            admin_data = {
                'email': request.POST.get('email'),
                'username': request.POST.get('username'),
                'password': request.POST.get('password'),
                'first_name': request.POST.get('first_name'),
                'last_name': request.POST.get('last_name'),
                'role': 'admin'
            }
            success, user_id, error = AuthService.register(request, admin_data)
            if success:
                messages.success(request, "Administrateur créé avec succès.")
            else:
                messages.error(request, f"Erreur: {error}")
                
        elif action == 'suspend_medecin' and request.session.get('user_role') == 'admin':
            medecin_id = request.POST.get('medecin_id')
            success = AuthService.suspend_user(request, medecin_id)
            if success:
                messages.success(request, "Statut du médecin mis à jour avec succès.")
            else:
                messages.error(request, "Erreur lors de la mise à jour du statut.")
                
        elif action == 'delete_medecin' and request.session.get('user_role') == 'admin':
            medecin_id = request.POST.get('medecin_id')
            success = AuthService.delete_user(request, medecin_id)
            if success:
                messages.success(request, "Médecin supprimé définitivement.")
            else:
                messages.error(request, "Erreur lors de la suppression du médecin.")

    user_role = request.session.get('user_role')
    diagnostics = APIService.get_diagnostics(request)
    profile = APIService.get_patient_profile(request)
    patients_list = APIService.get_all_patients(request) or []
    
    current_user_data = {}
    if user_role == 'medecin' or user_role == 'admin':
        current_user_data = AuthService.get_user(request, request.session.get('user_id')) or {}

    medecins_list = []
    all_medecins = []
    selected_medecin = None
    medecin_diagnostics = []

    if user_role == 'admin':
        # Médecins actifs pour le dashboard principal
        medecins_list = AuthService.get_medecins(request) or []
        # Tous les médecins pour la gestion
        all_medecins = AuthService.get_all_medecins(request) or []
        
        # Gérer la vue détaillée d'un médecin (si on clique sur Voir l'activité)
        selected_medecin_id = request.GET.get('medecin_id')
        if selected_medecin_id:
            try:
                selected_medecin_id = int(selected_medecin_id)
                for m in all_medecins:
                    if m.get('id') == selected_medecin_id:
                        selected_medecin = m
                        break
                all_diagnostics = diagnostics or []
                
                # Robust filtering: compare as integers to avoid type mismatch
                medecin_patient_ids = []
                for p in patients_list:
                    mt_id = p.get('medecin_traitant_id')
                    if mt_id is not None:
                        try:
                            if int(mt_id) == selected_medecin_id:
                                medecin_patient_ids.append(p.get('id'))
                        except (ValueError, TypeError):
                            pass
                
                # Also compare patient IDs as integers
                medecin_diagnostics = []
                for d in all_diagnostics:
                    p_id = d.get('patient')
                    if p_id is not None:
                        try:
                            if int(p_id) in [int(x) for x in medecin_patient_ids]:
                                medecin_diagnostics.append(d)
                        except (ValueError, TypeError):
                            pass
                
                print(f"[ADMIN DEBUG] selected_medecin_id={selected_medecin_id} type={type(selected_medecin_id)}")
                print(f"[ADMIN DEBUG] patients_list count={len(patients_list)}")
                print(f"[ADMIN DEBUG] medecin_patient_ids={medecin_patient_ids}")
                print(f"[ADMIN DEBUG] all_diagnostics count={len(all_diagnostics)}")
                print(f"[ADMIN DEBUG] medecin_diagnostics count={len(medecin_diagnostics)}")
                if patients_list:
                    for p in patients_list[:3]:
                        print(f"[ADMIN DEBUG] patient: id={p.get('id')} mt_id={p.get('medecin_traitant_id')} type_mt={type(p.get('medecin_traitant_id'))}")
                if all_diagnostics:
                    for dd in all_diagnostics[:3]:
                        print(f"[ADMIN DEBUG] diag: id={dd.get('id')} patient={dd.get('patient')} type_p={type(dd.get('patient'))}")
                
            except ValueError:
                pass

    pending_count = sum(1 for d in diagnostics if d.get('status') == 'pending') if diagnostics else 0
    concordance = 89

    if user_role == 'medecin':
        # 1. Total patients
        total_patients = len(patients_list)
        # 2. Analyses en attente de validation (completed par l'IA mais pas validées par le médecin)
        analyses_attente = sum(1 for d in diagnostics if d.get('status') == 'completed')
        # 3. Analyses terminées aujourd'hui
        from datetime import date
        today_str = date.today().isoformat()
        analyses_today = sum(1 for d in diagnostics if d.get('status') in ['validated', 'rejected'] and d.get('updated_at', '').startswith(today_str))
        
        # Concordance rate
        concordance_diagnostics = [d for d in diagnostics if d.get('status') in ['validated', 'rejected']]
        accords = sum(1 for d in concordance_diagnostics if d.get('status') == 'validated')
        taux_accord = int((accords / len(concordance_diagnostics) * 100)) if concordance_diagnostics else 100
        concordance = taux_accord
    else:
        total_patients = len(patients_list)
        analyses_attente = pending_count
        analyses_today = 0

    # Gérer les diagnostics du jour pour l'administrateur
    from datetime import date, datetime, timedelta, timezone
    now_utc = datetime.now(timezone.utc)
    # Check both UTC date and UTC+1 date to cover timezone edge cases
    possible_dates = set()
    possible_dates.add(now_utc.strftime('%Y-%m-%d'))
    # Add local timezone date (UTC+1)
    local_now = now_utc + timedelta(hours=1)
    possible_dates.add(local_now.strftime('%Y-%m-%d'))
    
    diagnostics_today = []
    for d in (diagnostics or []):
        created = d.get('created_at', '')
        if any(created.startswith(day) for day in possible_dates):
            diagnostics_today.append(d)
    
    # If no diagnostics today, show the 10 most recent ones as fallback
    activity_label = "Activité de la Journée"
    diagnostics_activity = diagnostics_today
    if not diagnostics_today and diagnostics:
        diagnostics_activity = diagnostics[:10]
        activity_label = "Activité Récente (10 derniers)"
    
    # Build patient lookup for admin to enrich diagnostic data with names
    patients_lookup = {}
    for p in patients_list:
        patients_lookup[p.get('id')] = p
    
    context = {
        'diagnostics': diagnostics,
        'diagnostics_today': diagnostics_activity,
        'activity_label': activity_label,
        'patients_lookup': patients_lookup,
        'profile': profile,
        'patients': patients_list,
        'medecins': medecins_list,
        'all_medecins': all_medecins,
        'selected_medecin': selected_medecin,
        'medecin_diagnostics': medecin_diagnostics,
        'medecins_count': len(medecins_list),
        'pending_count': pending_count,
        'total_patients': total_patients,
        'analyses_attente': analyses_attente,
        'analyses_today': analyses_today,
        'concordance': concordance,
        'user_first_name': request.session.get('user_first_name', ''),
        'user_last_name': request.session.get('user_last_name', ''),
        'user_email': request.session.get('user_email'),
        'current_user_data': current_user_data,
        'user_role': user_role,
        'active_tab': request.GET.get('tab', 'dashboard')
    }
    # Choix du template selon le rôle
    if user_role == 'admin':
        template = 'dashboard_admin.html'
    elif user_role == 'medecin':
        template = 'dashboard_medecin.html'
    else:
        template = 'dashboard.html'

    return render(request, template, context)


def suspend_medecin(request, medecin_id):
    if not request.session.get('access_token') or request.session.get('user_role') != 'admin':
        return redirect('login')
    if request.method == 'POST':
        success = AuthService.suspend_user(request, medecin_id)
        if success:
            messages.success(request, "Statut du médecin mis à jour avec succès.")
        else:
            messages.error(request, "Erreur lors de la mise à jour du statut.")
    return redirect('/dashboard/?tab=medecins')


def delete_medecin(request, medecin_id):
    if not request.session.get('access_token') or request.session.get('user_role') != 'admin':
        return redirect('login')
    if request.method == 'POST':
        success = AuthService.delete_user(request, medecin_id)
        if success:
            messages.success(request, "Médecin supprimé définitivement.")
        else:
            messages.error(request, "Erreur lors de la suppression du médecin.")
    return redirect('/dashboard/?tab=medecins')


def upload_view(request):
    if not request.session.get('access_token'):
        return redirect('login')

    if request.method == 'POST' and request.FILES.get('image'):
        patient_id = request.POST.get('patient_id')
        success, result = APIService.upload_diagnostic(
            request, request.FILES['image'], patient_id=patient_id
        )
        if success:
            messages.success(request, "Image téléversée. Analyse en cours...")
            # Rediriger vers le dossier patient si on vient de là
            if patient_id:
                return redirect('patient_detail', patient_id=int(patient_id))
            return redirect('dashboard')
        else:
            messages.error(request, f"Erreur: {result}")
            if patient_id:
                return redirect('patient_detail', patient_id=int(patient_id))

    # GET : afficher la page d'upload classique
    patient_id = request.GET.get('patient_id')
    context = {
        'patient_id': patient_id,
        'user_role': request.session.get('user_role'),
    }
    return render(request, 'upload.html', context)


def result_view(request, diagnostic_id=None):
    if not request.session.get('access_token'):
        return redirect('login')

    if request.method == 'POST' and diagnostic_id:
        action = request.POST.get('action')
        comment = request.POST.get('comment', '')

        if action == 'comment':
            headers = APIService._get_headers(request)
            headers['Content-Type'] = 'application/json'
            try:
                response = requests.patch(
                    f"{settings.API_SERVICE_URL}diagnostics/{diagnostic_id}/update_result/",
                    headers=headers,
                    data=json.dumps({'medecin_comment': comment}),
                    timeout=10
                )
                if response.status_code == 200:
                    messages.success(request, "Commentaire enregistré.")
                else:
                    messages.error(request, f"Erreur: {response.text}")
            except Exception as e:
                messages.error(request, f"Erreur: {str(e)}")

        return redirect('result', diagnostic_id=diagnostic_id)

    # GET: عرض التشخيص
    diagnostic = None
    error_message = None

    if diagnostic_id:
        try:
            headers = APIService._get_headers(request)
            response = requests.get(
                f"{settings.API_SERVICE_URL}diagnostics/{diagnostic_id}/",
                headers=headers,
                timeout=5
            )
            if response.status_code == 200:
                diagnostic = response.json()
                APIService._enrich_with_b64(diagnostic)
            elif response.status_code == 404:
                error_message = "Diagnostic introuvable."
            elif response.status_code == 403:
                error_message = "Vous n'avez pas la permission de voir ce diagnostic."
            else:
                error_message = f"Erreur {response.status_code}"
        except Exception as e:
            error_message = f"Service indisponible: {str(e)}"

    context = {
        'diagnostic': diagnostic,
        'error_message': error_message,
        'user_role': request.session.get('user_role'),
        'user_email': request.session.get('user_email'),
    }
    return render(request, 'result.html', context)


def validate_diagnostic(request, diagnostic_id):
    if not request.session.get('access_token'):
        return redirect('login')

    if request.method == 'POST':
        comment = request.POST.get('comment', '')
        headers = APIService._get_headers(request)
        headers['Content-Type'] = 'application/json'
        try:
            response = requests.post(
                f"{settings.API_SERVICE_URL}diagnostics/{diagnostic_id}/validate/",
                headers=headers,
                data=json.dumps({'comment': comment}),
                timeout=10
            )
            if response.status_code == 200:
                messages.success(request, "Diagnostic validé avec succès.")
            else:
                messages.error(request, f"Erreur validation: {response.text}")
        except Exception as e:
            messages.error(request, f"Erreur: {str(e)}")

    return redirect('result', diagnostic_id=diagnostic_id)


def reject_diagnostic(request, diagnostic_id):
    if not request.session.get('access_token'):
        return redirect('login')

    if request.method == 'POST':
        comment = request.POST.get('comment', '')
        headers = APIService._get_headers(request)
        headers['Content-Type'] = 'application/json'
        try:
            response = requests.post(
                f"{settings.API_SERVICE_URL}diagnostics/{diagnostic_id}/reject/",
                headers=headers,
                data=json.dumps({'comment': comment}),
                timeout=10
            )
            if response.status_code == 200:
                messages.success(request, "Diagnostic rejeté.")
            else:
                messages.error(request, f"Erreur rejet: {response.text}")
        except Exception as e:
            messages.error(request, f"Erreur: {str(e)}")

    return redirect('result', diagnostic_id=diagnostic_id)


def patient_detail(request, patient_id):
    if not request.session.get('access_token'):
        return redirect('login')

    patient = APIService.get_patient(request, patient_id) or {}
    user_info = {}
    user_id = patient.get('user_id')
    if user_id:
        user_info = AuthService.get_user(request, user_id)

    full_patient = {
        'id': patient.get('id'),
        'user_id': patient.get('user_id'),
        'first_name': patient.get('first_name') or user_info.get('first_name', ''),
        'last_name': patient.get('last_name') or user_info.get('last_name', ''),
        'email': user_info.get('email', ''),
        'telephone': patient.get('telephone') or user_info.get('telephone', ''),
        'created_at': patient.get('created_at'),
    }

    diagnostics = APIService.get_diagnostics(request)
    patient_diagnostics = [d for d in diagnostics if d.get('patient') == patient_id]

    context = {
        'patient': full_patient,
        'diagnostics': patient_diagnostics,
        'user_email': request.session.get('user_email'),
        'user_role': request.session.get('user_role')
    }
    return render(request, 'patient_detail.html', context)


def delete_patient(request, patient_id):
    if not request.session.get('access_token'):
        return redirect('login')

    if request.method == 'POST':
        patient = APIService.get_patient(request, patient_id)
        user_id = patient.get('user_id') if patient else None

        api_deleted = APIService.delete_patient(request, patient_id)

        if user_id:
            AuthService.delete_user(request, user_id)

        if api_deleted:
            messages.success(request, "Patient supprimé avec succès.")
        else:
            messages.error(request, "Erreur lors de la suppression du patient.")

    return redirect('dashboard')


def download_diagnostic(request, diagnostic_id):
    if not request.session.get('access_token'):
        return redirect('login')

    diagnostic = None
    try:
        headers = APIService._get_headers(request)
        response = requests.get(
            f"{settings.API_SERVICE_URL}diagnostics/{diagnostic_id}/",
            headers=headers,
            timeout=5
        )
        if response.status_code == 200:
            diagnostic = response.json()
    except Exception:
        pass

    if not diagnostic:
        messages.error(request, "Impossible de télécharger ce diagnostic.")
        return redirect('dashboard')

    from django.utils import timezone

    # ── Mapping des noms complets ──
    CLASS_NAMES_FR = {
        'nv': 'Naevus mélanocytaire',
        'mel': 'Mélanome',
        'bkl': 'Kératose bénigne',
        'bcc': 'Carcinome basocellulaire',
        'akiec': 'Kératose actinique',
        'df': 'Dermatofibrome',
        'vasc': 'Lésion vasculaire',
    }

    # ── Image originale en Base64 pour le PDF ──
    if diagnostic and diagnostic.get('image'):
        try:
            img_url = diagnostic['image']
            internal_url = img_url.replace('localhost:9000', 'minio:9000')
            if internal_url.startswith('https://minio:9000'):
                internal_url = internal_url.replace('https://minio:9000', 'http://minio:9000')
            resp = requests.get(internal_url, timeout=5)
            if resp.status_code == 200:
                import base64
                encoded = base64.b64encode(resp.content).decode('utf-8')
                diagnostic['image_b64'] = f"data:image/jpeg;base64,{encoded}"
        except Exception as e:
            print("Erreur de conversion de l'image originale :", e)

    # ── Préparation des probabilités pour le graphique ──
    probabilities_list = []
    if diagnostic and diagnostic.get('all_probabilities'):
        for code, prob in diagnostic['all_probabilities'].items():
            probabilities_list.append({
                'code': code,
                'name': CLASS_NAMES_FR.get(code, code),
                'percent': round(prob * 100, 1)
            })
        probabilities_list.sort(key=lambda x: x['percent'], reverse=True)

    if diagnostic and diagnostic.get('prediction'):
        diagnostic['prediction_name'] = CLASS_NAMES_FR.get(diagnostic['prediction'], diagnostic['prediction'])
        
    if diagnostic and diagnostic.get('confidence') is not None:
        try:
            diagnostic['confidence_percent'] = float(diagnostic['confidence']) * 100
        except ValueError:
            diagnostic['confidence_percent'] = 0.0

    context = {
        'diagnostic': diagnostic,
        'probabilities_list': probabilities_list,
        'user_first_name': request.session.get('user_first_name', ''),
        'user_last_name': request.session.get('user_last_name', ''),
        'now': timezone.now()
    }
    return render(request, 'report_pdf.html', context)

def logout_view(request):
    AuthService.logout(request)
    return redirect('home')