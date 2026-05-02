# Projet : DermaDiag — Plateforme de Diagnostic Dermatologique par IA

**Réalisé par :** [BENSOULA ABDELBAHI ,HAMMACHE ABDELMALEK ,FERGUENE SID AHMED ,CHAFAI RABAH]    
**Année Universitaire :** 2025/2026  

---

## 1. Description du Projet

DermaDiag est une plateforme logicielle complète basée sur une architecture orientée microservices. L'objectif principal de ce projet est de concevoir un outil d'assistance médicale capable d'analyser des lésions dermatologiques à l'aide de l'intelligence artificielle (Deep Learning), afin de fournir un second avis automatisé et explicable aux professionnels de la santé.

## 2. Fonctionnalités Implémentées

- **Diagnostic Assisté par l'IA** : Modèle de Deep Learning (Swin Transformer) entraîné pour classifier 7 types de lésions cutanées.
- **Explicabilité (Explainable AI)** : Implémentation de l'algorithme Grad-CAM pour générer des cartes de chaleur (heat-maps) justifiant visuellement les prédictions du modèle.
- **Espaces Multi-utilisateurs** : 
  - **Médecin** : Gestion des dossiers patients, soumission d'images de lésions, historique des diagnostics et génération automatique de rapports médicaux en PDF.
  - **Administrateur** : Suivi de l'activité globale et gestion des droits d'accès des médecins.
- **Traitement Asynchrone** : Délégation des tâches lourdes (inférence de l'IA) à des workers en arrière-plan pour ne pas bloquer l'interface utilisateur.

## 3. Choix Techniques

Dans le cadre de ce projet, les technologies suivantes ont été étudiées et mises en œuvre :

- **Backend / API Principale** : Django & Django REST Framework
- **Service IA (Microservice indépendant)** : FastAPI, PyTorch
- **Files d'attente & Asynchronisme** : Celery, RabbitMQ (Broker), Redis
- **Bases de Données** : PostgreSQL
- **Stockage de Fichiers** : MinIO (Stockage orienté objet compatible AWS S3)
- **Frontend / Interface** : Django Templates, Bootstrap 5, JavaScript Vanilla
- **Virtualisation & Réseau** : Docker, Docker Compose, Traefik (Reverse Proxy)

## 4. Instructions de Lancement

L'ensemble de l'architecture a été conteneurisé afin d'assurer sa reproductibilité. Pour évaluer et lancer le projet sur votre machine :

1. Vérifiez que **Docker** et **Docker Compose** sont bien installés et en cours d'exécution.
2. Ouvrez un terminal à la racine du projet.
3. Lancez la construction et le démarrage des conteneurs via la commande :
   ```bash
   docker compose up -d
   ```
4. Une fois les services démarrés, l'interface web est accessible à l'adresse : **http://localhost:8081**

## 5. Données de Test (Démonstration)

Afin de faciliter l'évaluation de la plateforme, des comptes de test ont été préconfigurés :

- **Accès Administrateur** : `admin@example.com` / Mot de passe : `admin`
- **Accès Médecin** : `mohamed@gmail.com` / Mot de passe : `123456`

---
*Dépôt contenant le code source complet du projet universitaire.*
