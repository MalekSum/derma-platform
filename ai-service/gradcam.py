# ════════════════════════════════════════════════════════════════
# gradcam.py  —  GradCAM SwinModel · HAM10000
# ════════════════════════════════════════════════════════════════

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from torchvision import transforms
from PIL import Image
import cv2
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

# ── Constantes ───────────────────────────────────────────────────
NUM_CLASSES = 7
IMG_SIZE    = 224
MEAN        = [0.485, 0.456, 0.406]
STD         = [0.229, 0.224, 0.225]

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

# ─────────────────────────────────────────────────────────────────────────────
# 0.  PALETTE & THÈME PROFESSIONNEL
# ─────────────────────────────────────────────────────────────────────────────

# Couleurs principales
C_RED    = "#E63946"   # rouge vif
C_ORANGE = "#F4A261"   # orange/juin chaud
C_GREEN  = "#2A9D8F"   # vert teal professionnel
C_BLUE   = "#457B9D"   # bleu acier
C_LIGHT  = "#F1FAEE"   # fond très clair
C_DARK   = "#1D3557"   # bleu nuit (titres)
C_GREY   = "#A8DADC"   # gris-bleu doux

# Colormap CAM : noir → bleu → vert → orange → rouge (style thermique médical)
MEDICAL_CMAP = LinearSegmentedColormap.from_list(
    "medical_premium",
    [
        (0.00, "#0D1B2A"),   # noir profond  (activation nulle)
        (0.25, "#457B9D"),   # bleu acier
        (0.50, "#2A9D8F"),   # vert teal
        (0.75, "#F4A261"),   # orange chaud
        (1.00, "#E63946"),   # rouge vif     (activation maximale)
    ]
)

# ── Transforms ──────────────────────────────────────────────────
_cam_transform = transforms.Compose([
    transforms.Resize(IMG_SIZE),
    transforms.CenterCrop(IMG_SIZE),
    transforms.ToTensor(),
    transforms.Normalize(mean=MEAN, std=STD),
])

_display_transform = transforms.Compose([
    transforms.Resize(IMG_SIZE),
    transforms.CenterCrop(IMG_SIZE),
])

# ════════════════════════════════════════════════════════════════
# Utilitaires
# ════════════════════════════════════════════════════════════════

def preprocess_for_gradcam(image_input):
    if isinstance(image_input, str):
        img_pil = Image.open(image_input).convert('RGB')
    elif isinstance(image_input, np.ndarray):
        img_pil = Image.fromarray(image_input.astype(np.uint8)).convert('RGB')
    elif isinstance(image_input, Image.Image):
        img_pil = image_input.convert('RGB')
    else:
        raise TypeError(f"Type non supporté : {type(image_input)}")

    img_rgb = np.array(_display_transform(img_pil))   # (H, W, 3) uint8
    tensor  = _cam_transform(img_pil).unsqueeze(0)    # (1, 3, H, W)
    return tensor, img_rgb


def normalize_cam(cam: np.ndarray) -> np.ndarray:
    lo, hi = cam.min(), cam.max()
    return (cam - lo) / (hi - lo + 1e-8)


def upsample_cam(cam: np.ndarray, target_shape) -> np.ndarray:
    """Bilinear upsampling vers (H, W)."""
    return cv2.resize(cam, (target_shape[1], target_shape[0]),
                      interpolation=cv2.INTER_LINEAR)


def overlay_cam(img_rgb: np.ndarray, cam_norm: np.ndarray,
                alpha: float = 0.45) -> np.ndarray:
    """
    Superpose la CAM normalisée sur l'image RGB.
    Retourne un tableau float [0,1].
    """
    cam_up   = upsample_cam(cam_norm, img_rgb.shape)
    cam_rgba = MEDICAL_CMAP(cam_up)[:, :, :3]          # (H,W,3) float
    img_f    = img_rgb.astype(np.float32) / 255.0
    blended  = (1 - alpha) * img_f + alpha * cam_rgba
    return np.clip(blended, 0, 1).astype(np.float32)


# ════════════════════════════════════════════════════════════════
# GradCAMSwin 
# ════════════════════════════════════════════════════════════════

class GradCAMSwin(nn.Module):
    def __init__(self, model, grid_size: int = 7):
        super().__init__()
        self.model       = model
        self.grid_size   = grid_size
        self.gradients   = None
        self.activations = None
        self._hooks      = []
        self._register_hooks()

    def _register_hooks(self):
        # Résolution automatique de la couche cible (V3 ou V2)
        if hasattr(self.model, 'backbone'):
            target = self.model.backbone.norm   # Architecture V2
        else:
            target = self.model.norm            # Architecture V3 (timm direct)

        def _fwd(module, inp, out):
            self.activations = out.detach()

        def _bwd(module, grad_in, grad_out):
            self.gradients = grad_out[0].detach()

        self._hooks.append(target.register_forward_hook(_fwd))
        self._hooks.append(target.register_full_backward_hook(_bwd))

    def remove(self):
        for h in self._hooks:
            h.remove()
        self._hooks = []

    def forward(self, x, class_idx=None):
        device = next(self.model.parameters()).device
        self.model.eval()
        self.model.zero_grad()
        
        with torch.enable_grad():
            x_in = x.to(device).float()
            out   = self.model(x_in)
            probs = torch.softmax(out, dim=1).squeeze().cpu().detach().numpy()

            if class_idx is None:
                class_idx = int(out.argmax(dim=1).item())

            out[0, class_idx].backward()

        grads = self.gradients.cpu()    # shape inconnue — on aplatit proprement
        acts  = self.activations.cpu()  # idem

        # ── Aplatir en (L, C) quelle que soit la shape d'entrée ──────
        # Cas possibles : (L,C) ou (H,W,C) ou (1,L,C) ou (1,H,W,C)
        grads = grads.reshape(-1, grads.shape[-1])   # → (L, C)
        acts  = acts.reshape(-1, acts.shape[-1])     # → (L, C)

        w   = grads.mean(dim=0)                      # (C,)
        cam = (w * acts).sum(dim=-1)                 # (L,)
        cam = F.relu(cam).numpy()                    # (L,) numpy

        # ── Reshape → grille carrée ───────────────────────────────────
        L = cam.shape[0]
        g = self.grid_size

        if L == g * g:
            cam = cam.reshape(g, g)
        elif L > g * g:
            cam = cam[: g * g].reshape(g, g)
        else:
            # Cherche le meilleur carré possible
            side = max(1, int(np.sqrt(L)))
            if side * side != L:
                # Pad jusqu'au prochain carré parfait
                side = side + 1
            cam_padded = np.zeros(side * side, dtype=np.float32)
            cam_padded[:L] = cam
            cam = cam_padded.reshape(side, side)
            print(f"  ⚠️  L={L} → reshape {side}×{side} avec padding")

        return cam, class_idx, probs


# ════════════════════════════════════════════════════════════════
# Interface publique pour app.py
# ════════════════════════════════════════════════════════════════

def init_gradcam(model: nn.Module) -> GradCAMSwin:
    """
    Initialise le GradCAM sur le modèle.
    """
    gc = GradCAMSwin(model, grid_size=7)

    # Validation rapide avec image factice
    with torch.enable_grad():
        dummy = torch.randn(1, 3, IMG_SIZE, IMG_SIZE)
        cam, cls, probs = gc(dummy)
        print(f"[gradcam.py] GradCAMSwin validé — "
              f"CAM shape: {cam.shape} | Classe: {cls} ({CLASSES[cls]})")
        del dummy, cam, cls, probs

    return gc

def run_gradcam(gc_obj: GradCAMSwin,
                image_input,
                class_idx: int = None) -> dict:
    tensor, img_rgb = preprocess_for_gradcam(image_input)
    cam_raw, pred_idx, probs = gc_obj(tensor, class_idx=class_idx)

    cam_norm = normalize_cam(cam_raw)
    overlay  = overlay_cam(img_rgb, cam_norm)
    pred_class = CLASSES[pred_idx]
    
    # Pour API ou web qui attend une cam_array à la taille d'image
    cam_up = upsample_cam(cam_norm, img_rgb.shape)

    return {
        "class_code"  : pred_class,
        "class_name"  : CLASS_NAMES[pred_class],
        "confidence"  : float(probs[pred_idx] * 100),
        "all_probs"   : {cls: float(p * 100) for cls, p in zip(CLASSES, probs)},
        "cam_array"   : cam_up.astype(np.float32),
        "overlay_rgb" : overlay.astype(np.float32),
        "img_rgb"     : img_rgb,
    }