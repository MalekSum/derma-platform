# ════════════════════════════════════════════════════════════════
# app.py — AI Service DermaDiag (Swin Transformer + Grad-CAM)
# ════════════════════════════════════════════════════════════════
import os
import io
import base64
import logging
import numpy as np
from PIL import Image

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="DermaDiag AI Service", version="2.0.0")

# ── Chemins ──────────────────────────────────────────────────────
MODEL_PATH = os.path.join(os.path.dirname(__file__), "model", "best_model.pth")

# ── Chargement global (une seule fois au démarrage) ──────────────
model = None
gc_obj = None

try:
    from predict import load_model, predict as run_predict, CLASS_NAMES
    from gradcam import init_gradcam, run_gradcam

    if os.path.exists(MODEL_PATH):
        model = load_model(MODEL_PATH)
        gc_obj = init_gradcam(model)
        logger.info("✅ Modèle Swin + Grad-CAM chargés avec succès.")
    else:
        logger.warning(f"⚠️ Fichier modèle introuvable : {MODEL_PATH}")
except Exception as e:
    logger.error(f"❌ Erreur chargement modèle : {e}")


# ── Noms en français ─────────────────────────────────────────────
CLASS_NAMES_FR = {
    'nv'   : 'Naevus mélanocytaire',
    'mel'  : 'Mélanome',
    'bkl'  : 'Kératose bénigne',
    'bcc'  : 'Carcinome basocellulaire',
    'akiec': 'Kératose actinique',
    'df'   : 'Dermatofibrome',
    'vasc' : 'Lésion vasculaire',
}


def _numpy_to_base64_png(arr: np.ndarray) -> str:
    """Convertit un ndarray (H,W,3) float32 [0-1] en base64 PNG."""
    img_uint8 = (np.clip(arr, 0, 1) * 255).astype(np.uint8)
    pil_img = Image.fromarray(img_uint8)
    buffer = io.BytesIO()
    pil_img.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


# ════════════════════════════════════════════════════════════════
# Endpoints
# ════════════════════════════════════════════════════════════════

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "model_loaded": model is not None,
        "gradcam_ready": gc_obj is not None,
        "model_type": "SwinTransformer-S"
    }


@app.post("/predict")
async def predict_endpoint(file: UploadFile = File(...)):
    """
    Reçoit une image, retourne la prédiction + Grad-CAM.
    """
    # ── Validation du fichier ────────────────────────────────────
    if file.content_type not in ["image/jpeg", "image/png", "image/jpg"]:
        raise HTTPException(status_code=400, detail="Format image non supporté. Utilisez JPG ou PNG.")

    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert('RGB')
    except Exception as e:
        logger.exception("Erreur lecture image")
        raise HTTPException(status_code=400, detail=f"Image invalide : {e}")

    # ── Modèle non chargé → erreur explicite ─────────────────────
    if model is None:
        raise HTTPException(status_code=503, detail="Modèle IA non disponible.")

    # ── Prédiction ───────────────────────────────────────────────
    try:
        result = run_predict(model, image)
        pred_class = result["class_code"]
        confidence = result["confidence"]      # float entre 0 et 1
        all_probs  = result["all_probs"]       # dict {code: float 0-1}

        logger.info(f"Prédiction : {pred_class} ({confidence*100:.1f}%)")
    except Exception as e:
        logger.exception("Erreur prédiction")
        raise HTTPException(status_code=500, detail=f"Erreur prédiction : {e}")

    # ── Grad-CAM ─────────────────────────────────────────────────
    gradcam_b64 = None
    if gc_obj is not None:
        try:
            gc_result = run_gradcam(gc_obj, image)
            gradcam_b64 = _numpy_to_base64_png(gc_result["overlay_rgb"])
        except Exception as e:
            logger.warning(f"Grad-CAM échoué (non bloquant) : {e}")

    # ── Réponse ──────────────────────────────────────────────────
    return JSONResponse({
        "class":              pred_class,
        "class_name":         CLASS_NAMES_FR.get(pred_class, pred_class),
        "confidence":         round(confidence, 4),
        "all_probabilities":  {k: round(v, 4) for k, v in all_probs.items()},
        "gradcam_image":      gradcam_b64,   # base64 PNG ou null
    })
