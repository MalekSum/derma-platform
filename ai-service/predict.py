# ════════════════════════════════════════════════════════════════
# predict.py  —  Inférence SwinModel (HAM10000 · 7 classes)
# ════════════════════════════════════════════════════════════════
#
# UTILISATION (depuis ton coéquipier microservices) :
#
#   from predict import load_model, predict
#
#   model = load_model("best_model.pth")           # une seule fois au démarrage
#   result = predict(model, "chemin/vers/image.jpg")
#
#   # result = {
#   #   "class_code"  : "mel",
#   #   "class_name"  : "Melanome",
#   #   "confidence"  : 0.923,
#   #   "all_probs"   : {"nv": 0.03, "mel": 0.92, ...}
#   # }
#
# ════════════════════════════════════════════════════════════════

import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision import models, transforms
from PIL import Image
import numpy as np

# ── Constantes (identiques au notebook) ─────────────────────────
NUM_CLASSES  = 7
DROPOUT_RATE = 0.3
IMG_SIZE     = 224
MEAN         = [0.485, 0.456, 0.406]
STD          = [0.229, 0.224, 0.225]

CLASSES = ['akiec', 'bcc', 'bkl', 'df', 'mel', 'nv', 'vasc']

CLASS_NAMES = {
    'akiec': 'Keratose actinique',
    'bcc'  : 'Carcinome basocellulaire',
    'bkl'  : 'Keratose benigne',
    'df'   : 'Dermatofibrome',
    'mel'  : 'Melanome',
    'nv'   : 'Naevus melanocytaire',
    'vasc' : 'Lesion vasculaire',
}

# ── Architecture V1 (ancien modèle) ──────────────────────────────

class SwinClassifierHead(nn.Module):
    def __init__(self, in_features, num_classes, dropout=DROPOUT_RATE):
        super().__init__()
        self.head = nn.Sequential(
            nn.LayerNorm(in_features),
            nn.Dropout(p=dropout),
            nn.Linear(in_features, 512),
            nn.GELU(),
            nn.Dropout(p=0.2),
            nn.Linear(512, num_classes),
        )

    def forward(self, x):
        return self.head(x)


class SwinModel(nn.Module):
    def __init__(self, num_classes=NUM_CLASSES, dropout=DROPOUT_RATE):
        super().__init__()
        base        = models.swin_s(weights=None)
        in_features = base.head.in_features         # 768
        self.features   = nn.Sequential(*list(base.children())[:-1])
        self.classifier = SwinClassifierHead(in_features, num_classes, dropout)

    def forward(self, x):
        x = self.features(x)
        x = x.flatten(1)
        return self.classifier(x)


# ── Architecture V2 (nouveau modèle best_phase3 — basé timm) ────

class SwinModelV2(nn.Module):
    """Architecture timm avec backbone + head (LayerNorm + Linear)."""
    def __init__(self, num_classes=NUM_CLASSES):
        super().__init__()
        import timm
        # Créer un swin_small via timm (même architecture que l'entraînement)
        base = timm.create_model('swin_small_patch4_window7_224',
                                  pretrained=False, num_classes=0)
        self.backbone = base

        # Head personnalisé (identique au checkpoint)
        self.head = nn.Module()
        self.head.norm = nn.LayerNorm(768)
        self.head.fc = nn.Linear(768, num_classes)

    def forward(self, x):
        x = self.backbone(x)  # (B, 768)
        x = self.head.norm(x)
        x = self.head.fc(x)
        return x


# ── Architecture V3 (nouveau modèle best_phase3_seed777) ────────

def get_swin_model_v3(num_classes=NUM_CLASSES):
    """Architecture V3 issue de s-eff.ipynb (timm direct sans wrapper backbone)."""
    import timm
    model = timm.create_model('swin_small_patch4_window7_224', pretrained=False, num_classes=num_classes)
    model.head = nn.Sequential(
        nn.Dropout(p=DROPOUT_RATE),
        model.head
    )
    return model


# ── Transform val (identique au notebook) ───────────────────────
_val_transform = transforms.Compose([
    transforms.Resize(IMG_SIZE),
    transforms.CenterCrop(IMG_SIZE),
    transforms.ToTensor(),
    transforms.Normalize(mean=MEAN, std=STD),
])


# ════════════════════════════════════════════════════════════════
# Fonctions publiques
# ════════════════════════════════════════════════════════════════

def load_model(model_path: str, device: str = None):
    """
    Charge le modèle depuis un fichier .pth.
    Détecte automatiquement l'architecture (V1 ou V2) en inspectant les clés.
    """
    if device is None:
        device = 'cuda' if torch.cuda.is_available() else 'cpu'

    ckpt = torch.load(model_path, map_location=device, weights_only=False)

    # Extraire le state_dict depuis le checkpoint
    if isinstance(ckpt, dict) and 'model_state_dict' in ckpt:
        state = ckpt['model_state_dict']
        meta  = ckpt.get('metrics', {})
        print(f"[predict.py] Checkpoint chargé (model_state_dict) — "
              f"Val Acc {meta.get('val_acc', 0)*100:.2f}%  "
              f"Val F1 {meta.get('val_f1', 0):.4f}")
    elif isinstance(ckpt, dict) and 'model_state' in ckpt:
        state = ckpt['model_state']
        meta  = ckpt.get('metrics', {})
        print(f"[predict.py] Checkpoint chargé (model_state) — Metrics: {meta}")
    elif isinstance(ckpt, dict) and 'state_dict' in ckpt:
        state = ckpt['state_dict']
        meta  = ckpt.get('metrics', {})
        print(f"[predict.py] Checkpoint chargé (state_dict) — F1: {ckpt.get('f1_macro', 0):.4f} Metrics: {meta}")
    else:
        state = ckpt
        print("[predict.py] State dict direct chargé")

    # Nettoie le préfixe DataParallel si présent
    state = {k.replace('module.', ''): v for k, v in state.items()}

    # Auto-détection de l'architecture
    first_key = list(state.keys())[0]
    if first_key.startswith('backbone.'):
        print("[predict.py] Architecture V2 détectée (backbone + head)")
        model = SwinModelV2(num_classes=NUM_CLASSES)
    elif first_key.startswith('patch_embed.') or first_key.startswith('layers.'):
        print("[predict.py] Architecture V3 détectée (timm direct)")
        model = get_swin_model_v3(num_classes=NUM_CLASSES)
    else:
        print("[predict.py] Architecture V1 détectée (features + classifier)")
        model = SwinModel(num_classes=NUM_CLASSES, dropout=DROPOUT_RATE)

    model.load_state_dict(state, strict=True)
    model.to(device)
    model.eval()
    print(f"[predict.py] ✅ Modèle prêt sur {device}")
    return model


def predict(model: SwinModel,
            image_input,
            device: str = None) -> dict:
    """
    Prédit la classe d'une image de lésion cutanée.

    Paramètres
    ----------
    model       : SwinModel retourné par load_model()
    image_input : chemin (str) OU objet PIL.Image OU np.ndarray (H,W,3) uint8
    device      : 'cuda', 'cpu', ou None (auto-détecté depuis le modèle)

    Retourne
    --------
    dict avec :
        class_code  (str)   — ex. "mel"
        class_name  (str)   — ex. "Melanome"
        confidence  (float) — probabilité de la classe prédite, entre 0 et 1
        all_probs   (dict)  — {class_code: probabilité} pour les 7 classes
    """
    if device is None:
        device = next(model.parameters()).device

    # ── Chargement flexible de l'image ──────────────────────────
    if isinstance(image_input, str):
        img_pil = Image.open(image_input).convert('RGB')
    elif isinstance(image_input, np.ndarray):
        img_pil = Image.fromarray(image_input.astype(np.uint8)).convert('RGB')
    elif isinstance(image_input, Image.Image):
        img_pil = image_input.convert('RGB')
    else:
        raise TypeError(f"image_input doit être str, PIL.Image ou np.ndarray, "
                        f"reçu : {type(image_input)}")

    # ── Preprocessing ────────────────────────────────────────────
    tensor = _val_transform(img_pil).unsqueeze(0).to(device)  # (1, 3, 224, 224)

    # ── Inférence ────────────────────────────────────────────────
    with torch.no_grad():
        logits = model(tensor)                                  # (1, 7)
        probs  = F.softmax(logits, dim=1).squeeze().cpu().numpy()  # (7,)

    pred_idx    = int(probs.argmax())
    pred_code   = CLASSES[pred_idx]

    return {
        "class_code" : pred_code,
        "class_name" : CLASS_NAMES[pred_code],
        "confidence" : float(probs[pred_idx]),
        "all_probs"  : {cls: float(p) for cls, p in zip(CLASSES, probs)},
    }


# ════════════════════════════════════════════════════════════════
# Test rapide si exécuté directement :  python predict.py
# ════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    import sys

    model_path = sys.argv[1] if len(sys.argv) > 1 else "best_model.pth"
    image_path = sys.argv[2] if len(sys.argv) > 2 else None

    model = load_model(model_path)

    if image_path:
        result = predict(model, image_path)
        print("\n── Résultat ──────────────────────────────")
        print(f"  Classe prédite : {result['class_code'].upper()} — {result['class_name']}")
        print(f"  Confiance      : {result['confidence']*100:.1f}%")
        print("\n  Distribution complète :")
        for cls, prob in sorted(result['all_probs'].items(),
                                key=lambda x: -x[1]):
            bar  = '█' * int(prob * 30)
            flag = ' ← prédit' if cls == result['class_code'] else ''
            print(f"  {cls.upper():<6} : {prob*100:5.1f}%  {bar}{flag}")
    else:
        print("Usage : python predict.py best_model.pth chemin/image.jpg")
