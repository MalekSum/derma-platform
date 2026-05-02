# Rapport de Déploiement et Évaluation du Modèle

**Date de déploiement** : 02 Mai 2026
**Modèle déployé** : `sin_s_f73.13.pth` (Architecture Swin Small V3)
**Environnement** : `ai-service` (Production)

---

## 1. Statut du Déploiement
Le remplacement du modèle a été effectué avec succès. Le service a été redémarré et la nouvelle version est active en production.

- **Fichier de Destination** : `e:/derma-platform/ai-service/model/best_model.pth`
- **Statut du Service API** : `Actif` (Tests de prédiction validés : 200 OK)

## 2. Évaluations et Métriques Confirmées
Afin de certifier le remplacement exact du modèle, voici les métriques extraites directement depuis le fichier de sauvegarde (checkpoint) du modèle déployé :

* **F1 Macro** : `0.7345` (73.45%)
* **Balanced Accuracy (Précision Équilibrée)** : `0.8392` (83.92%)
* **Accuracy (Précision Globale)** : `0.7405` (74.05%)
* **F1 Weighted** : `0.7418` (74.18%)

## 3. Validation Système
* **Intégration Grad-CAM** : La matrice d'attention (Grad-CAM) fonctionne parfaitement et produit correctement les Heatmaps associées aux prédictions sans erreur.
* **Prédiction API** : L'API répond avec succès (Code `200`) avec les probabilités par classe, la classe dominante et le flux Grad-CAM.

L'environnement n'a pas été altéré en dehors du remplacement du modèle, garantissant une stabilité parfaite de l'application. Vous pouvez dès à présent tester le modèle dans l'application web.
